"""The five CrewAI agents, their tools, tasks and prompts (live mode only).

Every method of TravelCrew runs ONE agent task and returns a validated Pydantic
object. Results travel between agents only as this validated JSON, never as free
text. Knowledge of retries and fallback lives in services/agent_service.py.

This module is imported only when live mode is used, so mock mode starts quickly.
"""

import json
import logging

from app.config import Settings  # imported first: it switches CrewAI telemetry off

from crewai import LLM, Agent, Crew, Process, Task
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.context import PlanContext, PlanDraft
from app.exceptions import AgentOutputError, LLMUnavailableError
from app.schemas import (
    AgentOutput, BudgetBreakdown, BudgetReview, CheaperOption, FinalSummary, ItineraryChoice,
    ReplacementPlan, SinglePromptPlan, TransportHotelChoice, TripBrief, WeatherAdvice,
)
from app.utils.itinerary import SLOTS, Itinerary, SlotKey, activity_times, fitting_slots
from app.utils.json_parser import parse_model

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ LLM
def build_llm(settings: Settings):
    """Create the CrewAI LLM for the provider chosen in .env."""
    if settings.llm_provider == "gemini":
        return LLM(model=f"gemini/{settings.llm_model}", api_key=settings.llm_api_key,
                   client_params={"http_options": {"timeout": settings.llm_timeout_seconds * 1000}})
    # Groq offers an OpenAI-compatible API, so CrewAI's OpenAI client is used with Groq's URL.
    return LLM(model=settings.llm_model, provider="openai", base_url=settings.groq_base_url,
               api_key=settings.llm_api_key, timeout=settings.llm_timeout_seconds)


# ------------------------------------------------------------------ tools
class DestinationInput(BaseModel):
    destination_id: str = Field(description="Destination id, for example 'hunza'")


class RouteInput(BaseModel):
    origin: str = Field(description="Starting city id, for example 'lahore'")
    destination: str = Field(description="Destination id, for example 'hunza'")


class DatasetTool(BaseTool):
    """Base for tools that read the dataset records of the current trip."""

    name: str = "dataset_tool"
    description: str = "Reads the dataset"
    ctx: PlanContext = Field(exclude=True)

    def _wrong_destination(self, destination_id: str) -> str | None:
        expected = self.ctx.destination.id
        if destination_id.strip().lower() != expected:
            return f"Error: this trip goes to '{expected}'. Call the tool again with that id."
        return None

    def _run(self, **kwargs) -> str:
        raise NotImplementedError


class HotelTool(DatasetTool):
    name: str = "get_available_hotels"
    description: str = "Lists every hotel that may be selected, with id, tier, PKR price per night and rating."
    args_schema: type[BaseModel] = DestinationInput

    def _run(self, destination_id: str) -> str:
        return self._wrong_destination(destination_id) or json.dumps([
            {"id": h.id, "name": h.name, "tier": h.tier, "price_per_night": float(h.price_per_night),
             "rating": h.rating} for h in self.ctx.hotels])


class RouteTool(DatasetTool):
    name: str = "get_available_routes"
    description: str = "Lists every transport option between two cities, with id, mode, one-way PKR fare and hours."
    args_schema: type[BaseModel] = RouteInput

    def _run(self, origin: str, destination: str) -> str:
        if origin.strip().lower() != self.ctx.request.from_:
            return f"Error: this trip starts in '{self.ctx.request.from_}'. Call the tool again with that id."
        return self._wrong_destination(destination) or json.dumps([
            {"id": r.id, "mode": r.mode, "price_per_person": float(r.price_per_person),
             "estimated_hours": r.estimated_hours} for r in self.ctx.routes])


class PlaceTool(DatasetTool):
    name: str = "get_places"
    description: str = ("Lists every place that may be visited, with id, category, PKR entry fee, "
                        "duration and the day slots it fits.")
    args_schema: type[BaseModel] = DestinationInput

    def _run(self, destination_id: str) -> str:
        return self._wrong_destination(destination_id) or json.dumps([
            {"id": p.id, "name": p.name, "category": p.category, "entry_fee": float(p.entry_fee),
             "duration_hours": p.duration_hours, "fits_slots": fitting_slots(p),
             "lat": p.latitude, "lng": p.longitude} for p in self.ctx.places.values()])


class DestinationInfoTool(DatasetTool):
    name: str = "get_destination_info"
    description: str = "Returns general information about the destination: climate, best months, food and local costs."
    args_schema: type[BaseModel] = DestinationInput

    def _run(self, destination_id: str) -> str:
        return self._wrong_destination(destination_id) or json.dumps({
            **self.ctx.destination.model_dump(
                mode="json", include={"id", "name", "weather_info", "best_months", "food_rates",
                                      "local_transport_per_day"}),
            "season_warning": self.ctx.season_warning})


class WeatherTool(DatasetTool):
    name: str = "get_trip_weather"
    description: str = "Returns the estimated temperature and rain for every day of the trip."
    args_schema: type[BaseModel] = DestinationInput

    def _run(self, destination_id: str) -> str:
        return self._wrong_destination(destination_id) or self.ctx.weather.model_dump_json()


# ------------------------------------------------------------------ few-shot examples
# The IDs below are deliberately fake ("example_...") so they can never pass validation.
EXAMPLES: dict[type[AgentOutput], str] = {
    TripBrief: '{"trip_focus": "A relaxed 3-day family trip with easy outdoor stops.", '
               '"transport_hotel_instructions": "Choose a standard hotel and a short road journey.", '
               '"activities_instructions": "Prefer family and nature places, at most three per day.", '
               '"weather_instructions": "Check for rain and list warm clothes if nights are cold.", '
               '"budget_instructions": "Keep the plan inside the budget; reduce the hotel cost first."}',
    TransportHotelChoice: '{"route_id": "example_route", "hotel_id": "example_hotel", '
                          '"reason": "The bus saves money and the standard hotel suits a balanced style."}',
    ItineraryChoice: '{"days": [{"day": 1, "morning": null, "afternoon": "example_museum", '
                     '"evening": "example_bazaar"}, {"day": 2, "morning": "example_lake", '
                     '"afternoon": null, "evening": null}], '
                     '"reason": "Day 1 is light after the journey and day 2 follows the nature interest."}',
    WeatherAdvice: '{"summary": "Estimated days are mild and nights are cold, with a small chance of rain.", '
                   '"packing_list": ["Warm jacket", "Walking shoes", "Umbrella"], '
                   '"travel_tips": ["Start early because it gets dark soon."]}',
    BudgetReview: '{"verdict": "over_budget", "explanation": "The calculated total is above the budget and the '
                  'hotel is the largest part of the cost.", '
                  '"revision_requests": ["Ask for a cheaper hotel", "Replace one paid activity"]}',
    CheaperOption: '{"option_id": "example_hotel", "reason": "It has the best rating among the cheaper options."}',
    ReplacementPlan: '{"replacements": [{"place_id": "example_paid", "replacement_id": "example_free"}]}',
    FinalSummary: '{"title": "3-Day Family Escape to the Hills", "summary": "Travel by road, stay in a standard '
                  'hotel and enjoy easy walks and viewpoints together. The plan fits the budget.", '
                  '"travel_tips": ["Confirm road conditions before leaving."]}',
    SinglePromptPlan: '{"route_id": "example_route", "hotel_id": "example_hotel", "food_tier": "balanced", '
                      '"days": [{"day": 1, "morning": null, "afternoon": "example_museum", "evening": null}]}',
}

UNAVAILABLE_SIGNS = ("429", "quota", "rate limit", "rate_limit", "resource_exhausted", "401", "403", "api key",
                     "api_key", "unauthenticated", "permission", "connection", "connect", "timeout",
                     "timed out", "503", "502", "500", "unavailable", "not_found", "404", "not found")


# ------------------------------------------------------------------ crew
class TravelCrew:
    """Five cooperating CrewAI agents for one trip."""

    def __init__(self, settings: Settings, ctx: PlanContext, llm=None):
        self.ctx = ctx
        self._timeout = settings.llm_timeout_seconds
        self._llm = llm or build_llm(settings)
        rules = ("Use only IDs returned by your tools and never invent hotels, places, fares or timings. "
                 "Never calculate money yourself; Python does all calculations.")
        info = DestinationInfoTool(ctx=ctx)
        self.coordinator = self._agent(
            "Travel Planning Coordinator",
            "Understand the traveller's request, guide the specialist agents and present one clear plan.",
            f"You have led travel teams in Pakistan for years and write short, practical instructions. {rules}",
            [info])
        self.transport_hotel = self._agent(
            "Transport and Hotel Specialist",
            "Select one transport route and one hotel that suit the style, group size and budget.",
            f"You compare fares, journey hours and hotel tiers and pick the best value. {rules}",
            [HotelTool(ctx=ctx), RouteTool(ctx=ctx)])
        self.activities = self._agent(
            "Activities Planner",
            "Create a practical day-by-day itinerary that follows the traveller's interests.",
            f"You know that good days are not rushed, places never repeat and nearby places go together. {rules}",
            [PlaceTool(ctx=ctx), info])
        self.weather = self._agent(
            "Weather and Packing Advisor",
            "Explain the estimated weather and prepare a useful packing checklist.",
            f"You always say that sample weather is an estimate and not a live forecast. {rules}",
            [WeatherTool(ctx=ctx), info])
        self.budget = self._agent(
            "Budget Reviewer",
            "Judge the calculated costs against the budget and request cheaper options when needed.",
            f"You are honest: an over-budget plan is never called affordable. {rules}", [])

    def _agent(self, role: str, goal: str, backstory: str, tools: list[BaseTool]) -> Agent:
        return Agent(role=role, goal=goal, backstory=backstory, tools=tools, llm=self._llm,
                     allow_delegation=False, verbose=False, max_iter=6, max_retry_limit=0,
                     max_execution_time=self._timeout)

    def _run(self, agent: Agent, instructions: str, schema: type[AgentOutput], feedback: str):
        """Run one task in a sequential crew and validate the JSON answer."""
        description = instructions
        if feedback:
            description += (f"\n\nYour previous answer was rejected: {feedback}\n"
                            "Correct these problems and answer again.")
        # Braces are placeholders in CrewAI task text only when inputs are given; none are given here.
        task = Task(
            description=description, agent=agent,
            expected_output="Only one JSON object, without markdown or extra text, in exactly this format "
                            f"(example values):\n{EXAMPLES[schema]}")
        crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False)
        try:
            text = crew.kickoff().raw
        except Exception as exc:  # providers raise many different exception types
            # The provider's text may contain request details, so only the type is logged.
            logger.warning("AI call failed for %s: %s", agent.role, type(exc).__name__)
            reason = f"{type(exc).__name__} {exc}".lower()
            if any(sign in reason for sign in UNAVAILABLE_SIGNS):
                raise LLMUnavailableError(type(exc).__name__) from exc
            raise AgentOutputError("The model could not finish the task") from exc
        return parse_model(text or "", schema)

    def _request_json(self) -> str:
        return self.ctx.request.model_dump_json(by_alias=True)

    # ---------------------------------------------------- Agent 1: Coordinator
    def trip_brief(self, feedback: str = "") -> TripBrief:
        return self._run(self.coordinator, (
            "Analyse this trip request and write short instructions for each specialist agent.\n"
            f"Trip request: {self._request_json()}\n"
            f"Rough budget targets in PKR (calculated by Python): {_money(self.ctx.targets)}\n"
            f"Use get_destination_info with destination_id '{self.ctx.destination.id}'."), TripBrief, feedback)

    def final_summary(self, draft: PlanDraft, breakdown: BudgetBreakdown, review: BudgetReview,
                      advice: WeatherAdvice, feedback: str = "") -> FinalSummary:
        facts = {
            "transport": draft.route.mode, "hotel": draft.hotel.name,
            "itinerary": {f"day {d} {s}": self.ctx.places[p].name for (d, s), p in draft.itinerary.items()},
            "weather": advice.summary, "within_budget": breakdown.within_budget,
            "total_cost": float(breakdown.total_cost), "shortfall": float(breakdown.shortfall),
            "budget_review": review.explanation, "season_warning": self.ctx.season_warning,
        }
        return self._run(self.coordinator, (
            "Combine the specialists' results into a title, a friendly 2-4 sentence summary and travel tips.\n"
            f"Trip request: {self._request_json()}\nApproved results: {json.dumps(facts)}\n"
            "Do not mention any place, hotel or amount that is not in the approved results. "
            "If within_budget is false, say so clearly."), FinalSummary, feedback)

    # ---------------------------------------------------- Agent 2: Transport and Hotel
    def transport_hotel_choice(self, brief: TripBrief, feedback: str = "") -> TransportHotelChoice:
        r = self.ctx.request
        return self._run(self.transport_hotel, (
            "Select exactly one route and one hotel.\n"
            f"Trip request: {self._request_json()}\n"
            f"Coordinator's instructions: {brief.transport_hotel_instructions}\n"
            f"Rough budget targets in PKR: {_money(self.ctx.targets)}\n"
            "Remember: fares are one-way per person and two travellers share a room.\n"
            f"Call get_available_routes with origin '{r.from_}' and destination '{r.to}', and "
            f"get_available_hotels with destination_id '{r.to}'."), TransportHotelChoice, feedback)

    def cheaper_option(self, kind: str, current, options: list, feedback: str = "") -> CheaperOption:
        rows = [o.model_dump(mode="json", by_alias=True) for o in [current, *options]]
        return self._run(self.transport_hotel, (
            f"The Budget Agent reports that the plan is over budget. Choose a cheaper {kind} option.\n"
            f"Trip request: {self._request_json()}\nCurrent option: {json.dumps(rows[0])}\n"
            f"Allowed cheaper options: {json.dumps(rows[1:])}\n"
            "Do not call tools. option_id must be the id of one allowed option."), CheaperOption, feedback)

    # ---------------------------------------------------- Agent 3: Activities
    def itinerary(self, brief: TripBrief, slots: list[SlotKey], feedback: str = "") -> ItineraryChoice:
        by_day: dict[int, list[str]] = {}
        for day, slot in slots:
            by_day.setdefault(day, []).append(slot)
        return self._run(self.activities, (
            "Create the day-by-day itinerary.\n"
            f"Trip request: {self._request_json()}\n"
            f"Coordinator's instructions: {brief.activities_instructions}\n"
            f"Slots in which the travellers are at the destination: {json.dumps(by_day)}\n"
            f"Call get_places with destination_id '{self.ctx.destination.id}'. Rules:\n"
            "- Fill only the listed slots and leave out days without slots.\n"
            "- A place may be used only in a slot from its fits_slots list, and only once in the whole trip.\n"
            "- Every day with a morning or afternoon slot needs at least one place.\n"
            "- Prefer the traveller's interests. Use null for a slot that should stay free."),
            ItineraryChoice, feedback)

    def free_replacements(self, itinerary: Itinerary, paid: list[SlotKey], feedback: str = "") -> ReplacementPlan:
        used = set(itinerary.values())
        rows = []
        for key in paid:
            place = self.ctx.places[itinerary[key]]
            rows.append({"place_id": place.id, "name": place.name, "category": place.category,
                         "allowed_replacement_ids": {
                             p.id: f"{p.name} ({p.category})" for p in self.ctx.places.values()
                             if p.entry_fee == 0 and p.id not in used and activity_times(p, key[1])}})
        return self._run(self.activities, (
            "The Budget Agent reports that the plan is over budget. Suggest a free replacement for each paid "
            f"place below.\nTrip request: {self._request_json()}\nPaid places: {json.dumps(rows)}\n"
            "Do not call tools. Use each replacement only once and skip places without allowed replacements."),
            ReplacementPlan, feedback)

    # ---------------------------------------------------- Agent 4: Weather
    def weather_advice(self, brief: TripBrief, feedback: str = "") -> WeatherAdvice:
        return self._run(self.weather, (
            "Summarise the weather, then give a packing checklist and weather-related travel tips.\n"
            f"Trip request: {self._request_json()}\n"
            f"Coordinator's instructions: {brief.weather_instructions}\n"
            f"Call get_trip_weather with destination_id '{self.ctx.destination.id}'. "
            "The summary must contain the word 'estimated'."), WeatherAdvice, feedback)

    # ---------------------------------------------------- Agent 5: Budget
    def budget_review(self, breakdown: BudgetBreakdown, minimum, instructions: str,
                      feedback: str = "") -> BudgetReview:
        return self._run(self.budget, (
            "Review these costs, which were calculated by Python. Do not recalculate them.\n"
            f"Costs in PKR: {breakdown.model_dump_json()}\n"
            f"Cheapest possible version of this trip in PKR: {float(minimum)}\n"
            f"Coordinator's instructions: {instructions}\n"
            "verdict must be 'within_budget' if within_budget is true, otherwise 'over_budget'. "
            "Explain the reason, and mention only amounts that appear above."), BudgetReview, feedback)

    # ---------------------------------------------------- Baseline for the evaluation
    def single_prompt_plan(self) -> SinglePromptPlan:
        """One general agent, one prompt, no tools, no review and no second chance."""
        ctx, planner = self.ctx, self._agent(
            "General Travel Assistant", "Plan the complete trip in a single answer.",
            "You are a general-purpose assistant.", [])
        places = [{"id": p.id, "category": p.category, "entry_fee": float(p.entry_fee),
                   "fits_slots": fitting_slots(p)} for p in ctx.places.values()]
        return self._run(planner, (
            "Plan this complete trip within the budget.\n"
            f"Trip request: {self._request_json()}\n"
            f"Routes (one-way fare per person): {[r.model_dump(mode='json', by_alias=True) for r in ctx.routes]}\n"
            f"Hotels: {[h.model_dump(mode='json') for h in ctx.hotels]}\nPlaces: {json.dumps(places)}\n"
            f"Food cost per person per day: {ctx.destination.food_rates.model_dump(mode='json')}\n"
            f"Local transport per day: {float(ctx.destination.local_transport_per_day)}\n"
            f"Each day has these slots: {list(SLOTS)}. Do not repeat a place."), SinglePromptPlan, "")


def _money(amounts: dict) -> str:
    return json.dumps({k: float(x) for k, x in amounts.items()})
