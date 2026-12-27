"""Measures plan quality and compares multi-agent planning with a single-pass baseline.

Run from the backend folder:   python -m app.services.evaluation_service

It uses the planner directly and never opens the database, so saved trips and
normal trip generation are not affected.

What is compared depends on LLM_MODE:
  live: five CrewAI agents   vs. one AI prompt (the comparison asked for in the proposal)
  mock: rule-based workflow  vs. the same rules without the budget loop (no AI at all)
"""

import argparse
import dataclasses
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Literal

from pydantic import BaseModel

from app.config import BACKEND_DIR, Settings, load_settings
from app.context import PlanContext, PlanDraft
from app.exceptions import AgentOutputError, LLMUnavailableError
from app.planner import TripPlanner
from app.schemas import PlanResultOut, SampleTrip, SinglePromptPlan
from app.services.agent_service import _default_crew
from app.services.budget_service import minimum_budget, price_draft
from app.services.progress import ProgressTracker
from app.utils import fallback
from app.utils.data_loader import TravelData
from app.utils.itinerary import SLOTS, Itinerary, activity_times, available_slots

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ models
class Candidate(BaseModel):
    """A plan reduced to its choices, so both approaches are scored in the same way."""

    route_id: str
    hotel_id: str
    food_tier: str
    itinerary: Itinerary


class PlanMetrics(BaseModel):
    """Scores of one plan. Every share is between 0 and 1."""

    produced: bool
    within_budget: bool = False
    total_cost: float | None = None
    completeness: float = 0
    interest_match: float = 0
    selection_validity: float = 0
    time_consistency: float = 0
    generation_seconds: float = 0
    used_fallback: bool = False
    error: str | None = None


class CaseResult(BaseModel):
    trip_id: str
    label: str
    budget_is_possible: bool
    multi_agent: PlanMetrics
    baseline: PlanMetrics


class Summary(BaseModel):
    plans: int
    produced: int
    budget_success_rate: float
    budget_success_rate_possible_trips: float
    completeness: float
    interest_match: float
    selection_validity: float
    time_consistency: float
    average_seconds: float
    plans_using_fallback: int


class EvaluationReport(BaseModel):
    data_kind: Literal["measured"] = "measured"
    generated_at: datetime
    mode: Literal["mock", "live"]
    model: str | None
    baseline_name: str
    notes: list[str]
    multi_agent: Summary
    baseline: Summary
    cases: list[CaseResult]


# ------------------------------------------------------------------ metric functions
def completeness(ctx: PlanContext, c: Candidate) -> float:
    """Share of required parts present: hotel, transport, and an activity on every usable day.

    A day spent completely on the road counts as complete.
    """
    route = next((r for r in ctx.routes if r.id == c.route_id), None)
    days = range(1, ctx.request.days + 1)
    usable = {d for d, _ in available_slots(route, ctx.request.days)} if route else set(days)
    planned = {d for (d, _), place in c.itinerary.items() if place in ctx.places}
    parts = [route is not None, c.hotel_id in {h.id for h in ctx.hotels}]
    parts += [d in planned or d not in usable for d in days]
    return sum(parts) / len(parts)


def interest_match(ctx: PlanContext, c: Candidate) -> float:
    """Matching visits divided by the matches that were possible with this dataset."""
    interests = ctx.request.interests
    chosen = {p for p in c.itinerary.values() if p in ctx.places}
    possible = min(len(chosen), sum(p.category in interests for p in ctx.places.values()))
    return sum(ctx.places[p].category in interests for p in chosen) / possible if possible else 0.0


def selection_validity(ctx: PlanContext, c: Candidate) -> float:
    """Share of selected IDs that really exist for this trip."""
    checks = [any(r.id == c.route_id for r in ctx.routes), any(h.id == c.hotel_id for h in ctx.hotels)]
    checks += [p in ctx.places for p in c.itinerary.values()]
    return sum(checks) / len(checks)


def time_consistency(ctx: PlanContext, c: Candidate) -> float:
    """Share of visits that respect travel time and opening hours and are not repeated."""
    route = next((r for r in ctx.routes if r.id == c.route_id), None)
    if route is None or not c.itinerary:
        return 0.0
    slots, seen, good = set(available_slots(route, ctx.request.days)), set(), 0
    for key, place_id in c.itinerary.items():
        place = ctx.places.get(place_id)
        good += bool(place and place_id not in seen and key in slots and activity_times(place, key[1]))
        seen.add(place_id)
    return good / len(c.itinerary)


def score(ctx: PlanContext, c: Candidate, seconds: float, used_fallback: bool = False) -> PlanMetrics:
    """Apply every metric. Costs are always calculated by costs.py, also for the baseline."""
    route = next((r for r in ctx.routes if r.id == c.route_id), None)
    hotel = next((h for h in ctx.hotels if h.id == c.hotel_id), None)
    validity = selection_validity(ctx, c)
    cost = None
    if route and hotel and validity == 1:  # a plan with invented items has no real price
        cost = price_draft(ctx, PlanDraft(route, hotel, c.food_tier, c.itinerary))
    return PlanMetrics(
        produced=True, within_budget=bool(cost and cost.within_budget),
        total_cost=float(cost.total_cost) if cost else None,
        completeness=completeness(ctx, c), interest_match=interest_match(ctx, c),
        selection_validity=validity, time_consistency=time_consistency(ctx, c),
        generation_seconds=round(seconds, 3), used_fallback=used_fallback)


def summarise(metrics: list[PlanMetrics], possible: list[bool]) -> Summary:
    """Averages over all requests. A plan that was not produced counts as zero."""
    def average(name: str) -> float:
        return round(mean(float(getattr(m, name)) for m in metrics), 3)

    feasible = [m.within_budget for m, ok in zip(metrics, possible) if ok]
    return Summary(
        plans=len(metrics), produced=sum(m.produced for m in metrics),
        budget_success_rate=average("within_budget"),
        budget_success_rate_possible_trips=round(mean(feasible), 3) if feasible else 0,
        completeness=average("completeness"), interest_match=average("interest_match"),
        selection_validity=average("selection_validity"), time_consistency=average("time_consistency"),
        average_seconds=average("generation_seconds"),
        plans_using_fallback=sum(m.used_fallback for m in metrics))


# ------------------------------------------------------------------ conversions
def from_result(plan: PlanResultOut) -> Candidate:
    itinerary = {(d.day, s): getattr(d, s).place_id for d in plan.days for s in SLOTS if getattr(d, s).place_id}
    return Candidate(route_id=plan.transport.id, hotel_id=plan.hotel.id,
                     food_tier=plan.budget.food_tier, itinerary=itinerary)


def from_single_prompt(plan: SinglePromptPlan) -> Candidate:
    itinerary = {(d.day, s): getattr(d, s) for d in plan.days for s in SLOTS if getattr(d, s)}
    return Candidate(route_id=plan.route_id, hotel_id=plan.hotel_id, food_tier=plan.food_tier, itinerary=itinerary)


def single_pass_rules(ctx: PlanContext) -> Candidate:
    """Mock baseline: the first rule-based choice, without review or optimisation."""
    choice = fallback.transport_hotel(ctx)
    route = next(r for r in ctx.routes if r.id == choice.route_id)
    return Candidate(route_id=choice.route_id, hotel_id=choice.hotel_id, food_tier=ctx.request.style,
                     itinerary=fallback.build_itinerary(ctx, available_slots(route, ctx.request.days)))


# ------------------------------------------------------------------ evaluation run
class EvaluationService:
    def __init__(self, settings: Settings, data: TravelData, crew_factory=_default_crew):
        if settings.llm_mode == "live" and not settings.llm_ready:
            raise ValueError("Live evaluation needs LLM_MODEL and an API key in .env")
        # The demo pause would falsify the measured time.
        self.settings = dataclasses.replace(settings, mock_step_delay=0)
        self.data = data
        self._crew_factory = crew_factory
        self._planner = TripPlanner(self.settings, data, crew_factory)

    def run(self, trips: list[SampleTrip] | None = None, pause: float = 0) -> EvaluationReport:
        trips = trips or [*self.data.sample_trips, *self.data.evaluation_trips]
        cases = []
        for index, trip in enumerate(trips):
            if index and pause:
                time.sleep(pause)  # helps with free-tier limits per minute
            logger.info("Evaluating %d/%d: %s", index + 1, len(trips), trip.id)
            cases.append(self._run_case(trip))
        possible = [c.budget_is_possible for c in cases]
        live = self.settings.llm_mode == "live"
        return EvaluationReport(
            generated_at=datetime.now(timezone.utc), mode=self.settings.llm_mode,
            model=f"{self.settings.llm_provider}/{self.settings.llm_model}" if live else None,
            baseline_name="Single AI prompt" if live else "Single-pass rules (no AI)",
            notes=self._notes(live),
            multi_agent=summarise([c.multi_agent for c in cases], possible),
            baseline=summarise([c.baseline for c in cases], possible), cases=cases)

    def _run_case(self, trip: SampleTrip) -> CaseResult:
        request = self.data.build_request(trip)
        ctx = self._planner.build_context(request)
        started = time.perf_counter()
        try:
            plan = self._planner.create_plan(f"evaluation-{trip.id}", request, ProgressTracker())
            multi = score(ctx, from_result(plan), time.perf_counter() - started, plan.fallback_used)
        except Exception as exc:
            multi = PlanMetrics(produced=False, error=type(exc).__name__,
                                generation_seconds=round(time.perf_counter() - started, 3))
        return CaseResult(trip_id=trip.id, label=trip.label, multi_agent=multi, baseline=self._baseline(ctx),
                          budget_is_possible=minimum_budget(ctx) <= request.budget)

    def _baseline(self, ctx: PlanContext) -> PlanMetrics:
        started = time.perf_counter()
        try:
            if self.settings.llm_mode == "live":
                candidate = from_single_prompt(self._crew_factory(self.settings, ctx).single_prompt_plan())
            else:
                candidate = single_pass_rules(ctx)
            return score(ctx, candidate, time.perf_counter() - started)
        except (AgentOutputError, LLMUnavailableError) as exc:
            # No fallback here: a failed single prompt is a real result of that approach.
            return PlanMetrics(produced=False, error=type(exc).__name__,
                               generation_seconds=round(time.perf_counter() - started, 3))

    @staticmethod
    def _notes(live: bool) -> list[str]:
        notes = ["All numbers were measured in this run; nothing is estimated or typed by hand.",
                 "Travel data is sample data, so the results describe the system, not real travel prices."]
        if live:
            notes.append("Plans marked as fallback were partly made by rules, not only by the AI.")
        else:
            notes.append("MOCK MODE: no AI model was used. This run shows only the effect of the budget "
                         "optimisation loop. It is NOT the single-AI-prompt comparison; run live mode for that.")
        return notes


# ------------------------------------------------------------------ report files
def to_markdown(report: EvaluationReport) -> str:
    rows = [("Plans produced", "produced", "{}"),
            ("Budget success rate (all trips)", "budget_success_rate", "{:.0%}"),
            ("Budget success rate (possible budgets only)", "budget_success_rate_possible_trips", "{:.0%}"),
            ("Itinerary completeness", "completeness", "{:.0%}"),
            ("Interest matching", "interest_match", "{:.0%}"),
            ("Valid hotel, transport and place IDs", "selection_validity", "{:.0%}"),
            ("Travel time consistency", "time_consistency", "{:.0%}"),
            ("Average generation time (seconds)", "average_seconds", "{:.3f}"),
            ("Plans that used fallback rules", "plans_using_fallback", "{}")]
    lines = ["# TripMind AI evaluation report", "",
             f"- Data: **{report.data_kind} results**", f"- Mode: **{report.mode}**",
             f"- Model: {report.model or 'none (rule-based)'}",
             f"- Generated: {report.generated_at:%Y-%m-%d %H:%M} UTC", f"- Trip requests: {len(report.cases)}", ""]
    lines += [f"> {note}" + "\n>" for note in report.notes[:-1]] + [f"> {report.notes[-1]}", ""]
    lines += [f"| Metric | Multi-agent workflow | {report.baseline_name} |", "|---|---|---|"]
    lines += [f"| {label} | {fmt.format(getattr(report.multi_agent, name))} "
              f"| {fmt.format(getattr(report.baseline, name))} |" for label, name, fmt in rows]
    lines += ["", "## Results per trip", "",
              f"| Trip | Budget possible | Multi-agent cost (PKR) | Within budget | {report.baseline_name} cost (PKR) "
              "| Within budget |", "|---|---|---|---|---|---|"]

    def cost(m: PlanMetrics) -> str:
        return f"{m.total_cost:,.0f}" if m.total_cost is not None else f"no valid plan {m.error or ''}".strip()

    def yes(value: bool) -> str:
        return "Yes" if value else "No"

    lines += [f"| {c.label} | {yes(c.budget_is_possible)} | {cost(c.multi_agent)} | {yes(c.multi_agent.within_budget)} "
              f"| {cost(c.baseline)} | {yes(c.baseline.within_budget)} |" for c in report.cases]
    return "\n".join(lines) + "\n"


def save_report(report: EvaluationReport, folder: Path) -> Path:
    """Mock and live reports have different names, so one never replaces the other."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"evaluation_{report.mode}.md"
    path.write_text(to_markdown(report), encoding="utf-8")
    path.with_suffix(".json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate TripMind AI plans")
    parser.add_argument("--limit", type=int, help="evaluate only the first N trips (saves AI quota)")
    parser.add_argument("--pause", type=float, default=0, help="seconds to wait between trips (free-tier limits)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    settings = load_settings()
    service = EvaluationService(settings, TravelData(settings.data_dir))
    trips = [*service.data.sample_trips, *service.data.evaluation_trips][:args.limit]
    path = save_report(service.run(trips, args.pause), BACKEND_DIR / "reports")
    print(f"Report saved: {path}")


if __name__ == "__main__":
    main()
