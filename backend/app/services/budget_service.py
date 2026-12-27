"""Budget check and optimisation (up to three complete rounds)."""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING

from app import costs
from app.context import PlanContext, PlanDraft
from app.schemas import BudgetBreakdown, OptimizationStep
from app.utils.data_loader import TIER_ORDER
from app.utils.itinerary import activity_times, refit

if TYPE_CHECKING:  # only for type hints, avoids a circular import
    from app.services.agent_service import AgentService
    from app.services.progress import ProgressTracker

MAX_ROUNDS = 3
CHEAPER_FOOD = {"comfort": "balanced", "balanced": "budget"}


def price_draft(ctx: PlanContext, draft: PlanDraft) -> BudgetBreakdown:
    """Calculate the cost of the current choices with costs.py."""
    return costs.calculate_budget(
        days=ctx.request.days, travelers=ctx.request.travelers, budget=ctx.request.budget,
        price_per_night=draft.hotel.price_per_night, fare=draft.route.price_per_person,
        food_rate=getattr(ctx.destination.food_rates, draft.food_tier),
        local_rate=ctx.destination.local_transport_per_day,
        entry_fees=[ctx.places[p].entry_fee for p in draft.itinerary.values()])


def minimum_budget(ctx: PlanContext) -> Decimal:
    """Cheapest possible version of the trip: every lowest price and only free activities."""
    return price_draft(ctx, PlanDraft(route=ctx.routes[0], hotel=ctx.hotels[0], food_tier="budget")).total_cost


@dataclass
class OptimizationResult:
    breakdown: BudgetBreakdown
    rounds: int = 0
    steps: list[OptimizationStep] = field(default_factory=list)


class BudgetOptimizer:
    """Asks the responsible agents for cheaper options; Python recalculates after every change.

    Order inside a round: hotel, transport, paid activities, food.
    """

    def __init__(self, ctx: PlanContext, agents: "AgentService", progress: "ProgressTracker"):
        self.ctx, self.agents, self.progress = ctx, agents, progress

    def optimize(self, draft: PlanDraft) -> OptimizationResult:
        """Changes the draft in place until it fits or three rounds are finished."""
        self.result = OptimizationResult(price_draft(self.ctx, draft))
        while not self.result.breakdown.within_budget and self.result.rounds < MAX_ROUNDS:
            self.result.rounds += 1
            self.progress.emit(
                "optimization_round", agent="budget", status="working",
                message=f"Optimisation round {self.result.rounds} of {MAX_ROUNDS}: "
                        f"reducing PKR {self.result.breakdown.shortfall:,.0f}")
            for step in (self._hotel, self._transport, self._activities, self._food):
                step(draft)
                if self.result.breakdown.within_budget:
                    break
        self.agents.rules.fill_empty_days(self.ctx, draft.itinerary, draft.slots(self.ctx.request.days))
        return self.result

    def _record(self, draft: PlanDraft, action: str, change: str) -> None:
        before = self.result.breakdown.total_cost
        self.result.breakdown = price_draft(self.ctx, draft)
        self.result.steps.append(OptimizationStep(
            round=self.result.rounds, action=action, change=change,
            total_before=before, total_after=self.result.breakdown.total_cost))

    def _hotel(self, draft: PlanDraft) -> None:
        """Downgrade by exactly one tier."""
        level = TIER_ORDER[draft.hotel.tier] - 1
        options = [h for h in self.ctx.hotels
                   if TIER_ORDER[h.tier] == level and h.price_per_night < draft.hotel.price_per_night]
        if options:
            old = draft.hotel
            draft.hotel = self.agents.choose_cheaper("hotel", old, options)
            self._record(draft, "hotel", f"{old.name} changed to {draft.hotel.name}")

    def _transport(self, draft: PlanDraft) -> None:
        """Select a cheaper route and adapt the itinerary to its travel time."""
        old = draft.route
        options = [r for r in self.ctx.routes if r.price_per_person < old.price_per_person]
        if options:
            options.sort(key=lambda r: r.price_per_person, reverse=True)
            draft.route = self.agents.choose_cheaper("transport", old, options)
            draft.itinerary = refit(draft.itinerary, self.ctx.places, draft.slots(self.ctx.request.days))
            self._record(draft, "transport", f"{old.mode} changed to {draft.route.mode}")

    def _activities(self, draft: PlanDraft) -> None:
        """Swap paid places for free ones, most expensive first, until the plan fits.

        If no free place is left, the last round uses unpaid free time instead.
        """
        places = self.ctx.places
        paid = sorted((k for k, p in draft.itinerary.items() if places[p].entry_fee > 0),
                      key=lambda k: places[draft.itinerary[k]].entry_fee, reverse=True)
        if not paid:
            return
        wanted = self.agents.suggest_free_places(draft.itinerary, paid)
        for key in paid:
            old = places[draft.itinerary[key]]
            new = self._valid_free_place(draft, key, wanted.get(old.id))
            if new:
                draft.itinerary[key] = new.id
                self._record(draft, "activity", f"{old.name} changed to {new.name} (free)")
            elif self.result.rounds == MAX_ROUNDS:
                del draft.itinerary[key]
                self._record(draft, "activity", f"{old.name} changed to free time")
            if self.result.breakdown.within_budget:
                return

    def _valid_free_place(self, draft: PlanDraft, key, wanted_id: str | None):
        """Use the agent's suggestion if it is still possible, otherwise the best free place."""
        place = self.ctx.places.get(wanted_id or "")
        if (place and place.entry_fee == 0 and place.id not in draft.itinerary.values()
                and activity_times(place, key[1])):
            return place
        return self.agents.rules.best_free_place(self.ctx, draft.itinerary, key)

    def _food(self, draft: PlanDraft) -> None:
        if draft.food_tier in CHEAPER_FOOD:
            old, draft.food_tier = draft.food_tier, CHEAPER_FOOD[draft.food_tier]
            self._record(draft, "food", f"{old} meals changed to {draft.food_tier} meals")
