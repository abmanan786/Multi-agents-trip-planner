"""Runs an agent's task with the AI or with rules, and validates the answer.

Mock mode: rules only.
Live mode: CrewAI agent -> validation -> up to two retries -> rules as the last resort.
"""

import logging
import re
from collections.abc import Callable
from decimal import Decimal
from typing import TypeVar

from app.config import Settings
from app.context import PlanContext, PlanDraft
from app.exceptions import AgentOutputError, LLMUnavailableError
from app.schemas import BudgetBreakdown, BudgetReview, FinalSummary, TripBrief, WeatherAdvice
from app.utils import fallback
from app.utils.itinerary import Itinerary, SlotKey, choice_to_itinerary

logger = logging.getLogger(__name__)
T = TypeVar("T")


def _default_crew(settings: Settings, ctx: PlanContext):
    from app.agents import TravelCrew  # slow import, needed only in live mode
    return TravelCrew(settings, ctx)


def check_amounts(text: str, allowed: list[Decimal], years: set[int]) -> None:
    """Reject invented prices: numbers of 1,000 or more must be known amounts."""
    known = {int(a) for a in allowed} | {round(a) for a in allowed} | years
    for raw in re.findall(r"\d[\d,]*", text):
        digits = raw.replace(",", "")
        if digits and int(digits) >= 1000 and int(digits) not in known:
            raise AgentOutputError(f"The amount {raw} is not one of the calculated values")


class AgentService:
    """One instance serves one trip."""

    rules = fallback

    def __init__(self, settings: Settings, ctx: PlanContext, crew_factory=_default_crew):
        self.ctx = ctx
        self._retries = settings.llm_max_retries
        self._crew = None
        # Which agents answered with the AI and which with rules.
        self.sources: dict[str, str] = {}
        self.ai_problem: str | None = None
        if settings.llm_mode == "live":
            if not settings.llm_ready:
                self.ai_problem = "the AI key or model name is not configured"
            else:
                try:
                    self._crew = crew_factory(settings, ctx)
                except Exception as exc:
                    logger.warning("CrewAI could not start: %s", type(exc).__name__)
                    self.ai_problem = "the AI agents could not start"

    def _run(self, agent: str, ask_ai: Callable[[str], T], use_rules: Callable[[], T]) -> T:
        """ask_ai receives the feedback about the previous invalid answer."""
        if self._crew is not None:
            feedback = ""
            for attempt in range(self._retries + 1):
                try:
                    answer = ask_ai(feedback)
                    # An agent that needed rules once in this trip stays marked "rules".
                    self.sources.setdefault(agent, "ai")
                    return answer
                except AgentOutputError as exc:
                    feedback = str(exc)[:600]
                    logger.info("%s: invalid answer %d (%s)", agent, attempt + 1, feedback)
                except LLMUnavailableError:
                    # Quota or network problem: do not waste time on more calls for this trip.
                    self._crew = None
                    self.ai_problem = "the AI service was unavailable or its limit was reached"
                    break
            else:
                self.ai_problem = self.ai_problem or "some AI answers were invalid"
        self.sources[agent] = "rules"
        return use_rules()

    def source(self, agent: str) -> str:
        return self.sources.get(agent, "rules")

    # ------------------------------------------------------------ coordinator
    def trip_brief(self) -> TripBrief:
        return self._run("coordinator", lambda fb: self._crew.trip_brief(fb),
                         lambda: self.rules.trip_brief(self.ctx))

    def final_summary(self, draft: PlanDraft, breakdown: BudgetBreakdown, review: BudgetReview,
                      advice: WeatherAdvice) -> FinalSummary:
        def ask(feedback: str) -> FinalSummary:
            answer = self._crew.final_summary(draft, breakdown, review, advice, feedback)
            self._check_text(" ".join([answer.title, answer.summary, *answer.travel_tips]), breakdown)
            return answer
        return self._run("coordinator", ask, lambda: self.rules.final_summary(self.ctx, draft, breakdown))

    # ------------------------------------------------------------ transport and hotel
    def choose_transport_hotel(self, brief: TripBrief) -> PlanDraft:
        routes = {r.id: r for r in self.ctx.routes}
        hotels = {h.id: h for h in self.ctx.hotels}

        def to_draft(answer) -> PlanDraft:
            if answer.route_id not in routes:
                raise AgentOutputError(f"Unknown route_id '{answer.route_id}'. Allowed: {list(routes)}")
            if answer.hotel_id not in hotels:
                raise AgentOutputError(f"Unknown hotel_id '{answer.hotel_id}'. Allowed: {list(hotels)}")
            return PlanDraft(routes[answer.route_id], hotels[answer.hotel_id], self.ctx.request.style)

        return self._run("transport_hotel",
                         lambda fb: to_draft(self._crew.transport_hotel_choice(brief, fb)),
                         lambda: to_draft(self.rules.transport_hotel(self.ctx)))

    def choose_cheaper(self, kind: str, current, options: list):
        """Pick one of the cheaper options (hotel or transport)."""
        if len(options) == 1:  # nothing to decide, so no AI call is spent
            return options[0]
        by_id = {o.id: o for o in options}

        def pick(answer):
            if answer.option_id not in by_id:
                raise AgentOutputError(f"Unknown option_id '{answer.option_id}'. Allowed: {list(by_id)}")
            return by_id[answer.option_id]

        return self._run("transport_hotel",
                         lambda fb: pick(self._crew.cheaper_option(kind, current, options, fb)),
                         lambda: pick(self.rules.cheaper_option(list(by_id))))

    # ------------------------------------------------------------ activities
    def choose_itinerary(self, brief: TripBrief, slots: list[SlotKey]) -> Itinerary:
        def convert(choice, every_day: bool = True) -> Itinerary:
            return choice_to_itinerary(choice, self.ctx.places, self.ctx.destination.id, slots, every_day)
        return self._run("activities", lambda fb: convert(self._crew.itinerary(brief, slots, fb)),
                         lambda: convert(self.rules.itinerary_choice(self.ctx, slots), every_day=False))

    def suggest_free_places(self, itinerary: Itinerary, paid: list[SlotKey]) -> dict[str, str]:
        """{paid place id: suggested free place id}. The optimiser checks every suggestion."""
        used = set(itinerary.values())
        if not any(p.entry_fee == 0 and p.id not in used for p in self.ctx.places.values()):
            return {}

        def ask(feedback: str) -> dict[str, str]:
            answer = self._crew.free_replacements(itinerary, paid, feedback)
            unknown = [r.replacement_id for r in answer.replacements if r.replacement_id not in self.ctx.places]
            if unknown:
                raise AgentOutputError(f"Unknown replacement ids: {unknown}")
            return {r.place_id: r.replacement_id for r in answer.replacements}

        # Without suggestions the optimiser picks the best matching free place itself.
        return self._run("activities", ask, dict)

    # ------------------------------------------------------------ weather
    def weather_advice(self, brief: TripBrief) -> WeatherAdvice:
        def ask(feedback: str) -> WeatherAdvice:
            answer = self._crew.weather_advice(brief, feedback)
            if "estimat" not in answer.summary.lower():
                raise AgentOutputError("The summary must say that the weather is estimated")
            return answer
        return self._run("weather", ask, lambda: self.rules.weather_advice(self.ctx))

    # ------------------------------------------------------------ budget
    def budget_review(self, breakdown: BudgetBreakdown, minimum: Decimal, brief: TripBrief) -> BudgetReview:
        expected = "within_budget" if breakdown.within_budget else "over_budget"

        def ask(feedback: str) -> BudgetReview:
            answer = self._crew.budget_review(breakdown, minimum, brief.budget_instructions, feedback)
            if answer.verdict != expected:  # Python's calculation always wins
                raise AgentOutputError(f"verdict must be '{expected}'")
            self._check_text(answer.explanation, breakdown, minimum)
            return answer
        return self._run("budget", ask, lambda: self.rules.budget_review(self.ctx, breakdown, minimum))

    def _check_text(self, text: str, breakdown: BudgetBreakdown, *extra: Decimal) -> None:
        amounts = [v for v in breakdown.model_dump().values() if isinstance(v, Decimal)]
        remaining = max(breakdown.budget - breakdown.total_cost, Decimal(0))
        year = self.ctx.request.start_date.year
        check_amounts(text, [*amounts, remaining, *extra], {year, year + 1})
