"""The complete multi-agent workflow for one trip."""

import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import costs
from app.config import Settings
from app.context import PlanContext, PlanDraft
from app.exceptions import InvalidTripError
from app.schemas import (
    ActivityOut, BudgetReport, DayOut, HotelOut, MapPoint, PlanResultOut, TransportOut, TripRequest,
    WeatherOut,
)
from app.services.agent_service import AgentService, _default_crew
from app.services.budget_service import BudgetOptimizer, minimum_budget, price_draft
from app.services.progress import ProgressTracker
from app.services.weather_service import WeatherService
from app.utils.data_loader import TravelData
from app.utils.itinerary import (
    SLOTS, activity_times, available_slots, feasible_routes, itinerary_problems, to_clock, travel_window,
)


class TripPlanner:
    """Coordinates the agents. It does not know about HTTP or the database."""

    def __init__(self, settings: Settings, data: TravelData, crew_factory=_default_crew,
                 weather_service: WeatherService | None = None):
        self.settings = settings
        self.data = data
        self._crew_factory = crew_factory
        self._weather = weather_service or WeatherService(data, settings.weather_provider)

    # ------------------------------------------------------------ preparation
    def check_request(self, request: TripRequest) -> None:
        """Dataset checks that a schema cannot do."""
        routes = self.data.routes_between(request.from_, request.to)
        if not routes:
            raise InvalidTripError("No transport is available between these cities")
        if not feasible_routes(routes, request.days):
            raise InvalidTripError(f"{request.days} days are not enough for this journey. Please add more days.")

    def build_context(self, request: TripRequest) -> PlanContext:
        self.check_request(request)
        destination = self.data.destinations[request.to]
        months = {(request.start_date + timedelta(days=i)).month for i in range(request.days)}
        warning = None
        if months & set(destination.difficult_months):
            warning = (f"{destination.name} is usually hard to reach in this season because of snow. "
                       "Check that the road is open before you travel or choose another month.")
        return PlanContext(
            request=request, destination=destination,
            routes=feasible_routes(self.data.routes_between(request.from_, request.to), request.days),
            hotels=self.data.hotels_for(request.to),
            places={p.id: p for p in self.data.places_for(request.to)},
            weather=self._weather.get_weather(destination, request.start_date, request.days),
            targets=costs.budget_shares(request.budget), season_warning=warning)

    def _pause(self) -> None:
        """Rules finish instantly; a short pause lets the demo show each agent working."""
        if self.settings.llm_mode == "mock" and self.settings.mock_step_delay:
            time.sleep(self.settings.mock_step_delay)

    # ------------------------------------------------------------ workflow
    def create_plan(self, plan_id: str, request: TripRequest, progress: ProgressTracker,
                    created_at: datetime | None = None) -> PlanResultOut:
        """Steps 3-12 of the workflow. Saving the plan is the caller's job."""
        started = time.perf_counter()
        ctx = self.build_context(request)
        agents = AgentService(self.settings, ctx, self._crew_factory)

        progress.set_stage("analysing_request", 5)
        progress.emit("plan_started", f"Planning a trip to {ctx.destination.name}")
        progress.agent_started("coordinator", "Analysing the request")
        self._pause()
        brief = agents.trip_brief()
        progress.agent_progress("coordinator", "Instructions sent to the specialist agents")

        progress.set_stage("selecting_transport_and_hotel", 20)
        progress.agent_started("transport_hotel", "Comparing transport and hotels")
        self._pause()
        draft = agents.choose_transport_hotel(brief)
        progress.agent_completed("transport_hotel", f"Selected {draft.route.mode} and {draft.hotel.name}",
                                 agents.source("transport_hotel"))

        progress.set_stage("planning_activities", 40)
        progress.agent_started("activities", "Building the day-by-day itinerary")
        self._pause()
        draft.itinerary = agents.choose_itinerary(brief, draft.slots(request.days))
        progress.agent_completed("activities", f"Planned {len(draft.itinerary)} activities",
                                 agents.source("activities"))

        progress.set_stage("checking_weather", 55)
        progress.agent_started("weather", "Preparing weather summary and packing list")
        self._pause()
        advice = agents.weather_advice(brief)
        progress.agent_completed("weather", "Weather summary and packing list are ready", agents.source("weather"))

        progress.set_stage("reviewing_budget", 70)
        progress.agent_started("budget", "Checking the calculated costs")
        self._pause()
        breakdown, minimum = price_draft(ctx, draft), minimum_budget(ctx)
        review = agents.budget_review(breakdown, minimum, brief)
        rounds, steps = 0, []
        if not breakdown.within_budget:
            progress.set_stage("optimizing_budget", 80)
            progress.emit("optimization_started", agent="budget", status="working",
                          message=f"Plan is PKR {breakdown.shortfall:,.0f} over budget; asking for cheaper options")
            self._pause()
            result = BudgetOptimizer(ctx, agents, progress).optimize(draft)
            breakdown, rounds, steps = result.breakdown, result.rounds, result.steps
            review = agents.budget_review(breakdown, minimum, brief)
        progress.agent_completed(
            "budget", "Plan fits the budget" if breakdown.within_budget else "Plan is still over budget",
            agents.source("budget"))

        progress.set_stage("writing_summary", 90)
        progress.agent_progress("coordinator", "Combining all results into the final plan")
        self._pause()
        final = agents.final_summary(draft, breakdown, review, advice)
        for name, state in progress.agents.items():  # an agent may have switched to rules later on
            state.source = agents.source(name)
        progress.agent_completed("coordinator", "Final plan is ready", agents.source("coordinator"))

        budget = BudgetReport(
            **breakdown.model_dump(), nights=costs.nights_for(request.days), rooms=costs.rooms_for(request.travelers),
            food_tier=draft.food_tier, target_shares=ctx.targets, minimum_estimated_budget=minimum,
            explanation=review.explanation, optimization_rounds=rounds, optimization_steps=steps)
        return self._assemble(plan_id, ctx, draft, budget, final, advice, agents, progress, created_at, started)

    # ------------------------------------------------------------ final response
    def _assemble(self, plan_id, ctx, draft, budget, final, advice, agents, progress, created_at, started):
        """Last hallucination check, then build the validated response."""
        r = ctx.request
        order = list(SLOTS)
        draft.itinerary = dict(sorted(draft.itinerary.items(), key=lambda i: (i[0][0], order.index(i[0][1]))))
        problems = itinerary_problems(draft.itinerary, ctx.places, ctx.destination.id, draft.slots(r.days))
        if draft.hotel not in ctx.hotels or draft.route not in ctx.routes or problems:
            raise ValueError(f"Invalid final plan: {problems}")
        tips = list(dict.fromkeys(
            ([ctx.season_warning] if ctx.season_warning else []) + final.travel_tips + advice.travel_tips))
        live = self.settings.llm_mode == "live"
        hotel_point = MapPoint(id=draft.hotel.id, name=draft.hotel.name, type="hotel",
                               latitude=draft.hotel.latitude, longitude=draft.hotel.longitude)
        visited = [ctx.places[p] for p in draft.itinerary.values()]
        return PlanResultOut(
            plan_id=plan_id, title=final.title, summary=final.summary, request=r,
            assumptions=self._assumptions(ctx, draft, agents.ai_problem), travel_tips=tips,
            hotel=HotelOut(**draft.hotel.model_dump(), nights=budget.nights, rooms=budget.rooms,
                           total_cost=budget.hotel_cost),
            transport=self._transport(ctx, draft, budget.transport_cost),
            days=self._days(ctx, draft),
            weather=WeatherOut(**ctx.weather.model_dump(), summary=advice.summary),
            packing_list=advice.packing_list, budget=budget,
            map_points=[hotel_point] + [
                MapPoint(id=p.id, name=p.name, type="place", latitude=p.latitude, longitude=p.longitude)
                for p in visited],
            agents=list(progress.agents.values()), planning_mode=self.settings.llm_mode,
            fallback_used=live and "rules" in agents.sources.values(),
            generation_seconds=round(time.perf_counter() - started, 3),
            created_at=created_at or datetime.now(timezone.utc))

    @staticmethod
    def _assumptions(ctx: PlanContext, draft: PlanDraft, ai_problem: str | None) -> list[str]:
        items = [
            "Hotels are fictional, and all prices are approximate sample values in PKR, not live prices.",
            "No booking or payment is made and availability is not checked.",
            "Two travellers share one room, and the return journey costs the same as the outbound journey.",
            "The outbound journey starts at 08:00 on day 1 and the return ends by 22:00 on the last day.",
            "A 5% buffer is added for small unexpected costs.",
            ctx.weather.note,
        ]
        if len(draft.itinerary) < len(draft.slots(ctx.request.days)):
            items.append("Some slots are free time because no suitable unused place was available or needed.")
        if ai_problem:
            items.append(f"Rule-based planning was used for some steps because {ai_problem}.")
        return items

    @staticmethod
    def _transport(ctx: PlanContext, draft: PlanDraft, total: Decimal) -> TransportOut:
        midnight = datetime.combine(ctx.request.start_date, datetime.min.time())
        arrival, departure = travel_window(draft.route, ctx.request.days)
        hours = draft.route.estimated_hours
        return TransportOut(
            **draft.route.model_dump(), round_trip_cost=total,
            outbound_departure=midnight + timedelta(hours=arrival - hours),
            outbound_arrival=midnight + timedelta(hours=arrival),
            return_departure=midnight + timedelta(hours=departure),
            return_arrival=midnight + timedelta(hours=departure + hours))

    @staticmethod
    def _days(ctx: PlanContext, draft: PlanDraft) -> list[DayOut]:
        r, open_slots = ctx.request, set(available_slots(draft.route, ctx.request.days))
        days = []
        for number in range(1, r.days + 1):
            slots = {}
            for slot, (start, end) in SLOTS.items():
                key = (number, slot)
                if key in draft.itinerary:
                    place = ctx.places[draft.itinerary[key]]
                    start, end = activity_times(place, slot)
                    slots[slot] = ActivityOut(
                        slot=slot, type="activity", start_time=to_clock(start), end_time=to_clock(end),
                        place_id=place.id, place_name=place.name, category=place.category,
                        estimated_duration_hours=place.duration_hours, entry_fee=place.entry_fee,
                        entry_fee_total=place.entry_fee * r.travelers,
                        latitude=place.latitude, longitude=place.longitude)
                else:
                    free = key in open_slots
                    slots[slot] = ActivityOut(
                        slot=slot, type="free_time" if free else "travel",
                        start_time=to_clock(start), end_time=to_clock(end),
                        place_name="Free time and rest" if free else "Travel time")
            days.append(DayOut(day=number, date=r.start_date + timedelta(days=number - 1), **slots))
        return days
