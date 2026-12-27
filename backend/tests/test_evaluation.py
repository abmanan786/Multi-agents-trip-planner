"""Metrics, comparison and report."""

import dataclasses
import json

import pytest

from app.services import evaluation_service as ev
from app.services.evaluation_service import Candidate, EvaluationService, PlanMetrics


@pytest.fixture
def ctx(planner, make_request):
    return planner.build_context(make_request(days=3, origin="Islamabad", to="Murree"))  # bus: 2 hours


def candidate(**changes) -> Candidate:
    values = {"route_id": "rte_islamabad_murree_bus", "hotel_id": "htl_murree_budget", "food_tier": "budget",
              "itinerary": {(1, "afternoon"): "plc_murree_04", (2, "morning"): "plc_murree_01",
                            (3, "morning"): "plc_murree_02"}}
    return Candidate(**{**values, **changes})


def test_perfect_candidate(ctx):
    m = ev.score(ctx, candidate(), 1.5)
    assert (m.completeness, m.selection_validity, m.time_consistency) == (1, 1, 1)
    assert m.interest_match == pytest.approx(2 / 3)  # nature and adventure match, shopping does not
    assert m.within_budget and m.generation_seconds == 1.5
    # hotel 2x3500, bus 2x400x2, food 3x2x800, local 3x2500, chairlift 700x2, all plus 5%
    assert m.total_cost == (7000 + 1600 + 4800 + 7500 + 1400) * 1.05


def test_missing_day_lowers_completeness(ctx):
    m = ev.score(ctx, candidate(itinerary={(1, "afternoon"): "plc_murree_04"}), 0)
    assert m.completeness == pytest.approx(3 / 5)  # hotel, transport and one of three days


def test_invented_items_lower_validity_and_have_no_price(ctx):
    m = ev.score(ctx, candidate(hotel_id="invented"), 0)
    assert m.selection_validity == pytest.approx(4 / 5)
    assert m.total_cost is None and not m.within_budget


def test_time_conflicts_are_found(ctx):
    itinerary = {(1, "morning"): "plc_murree_04",      # still travelling
                 (2, "morning"): "plc_murree_04",      # repeated
                 (2, "evening"): "plc_murree_02",      # closed
                 (3, "morning"): "plc_murree_01"}      # fine
    assert ev.time_consistency(ctx, candidate(itinerary=itinerary)) == 0.25


def test_failed_plans_count_as_zero():
    good = PlanMetrics(produced=True, within_budget=True, completeness=1)
    summary = ev.summarise([good, PlanMetrics(produced=False)], [True, False])
    assert summary.produced == 1 and summary.budget_success_rate == 0.5 and summary.completeness == 0.5
    assert summary.budget_success_rate_possible_trips == 1


def test_mock_report_is_labelled_and_saved(settings, data, tmp_path):
    report = EvaluationService(settings, data).run()
    assert len(report.cases) == 12 and report.data_kind == "measured" and report.model is None
    assert "no AI model was used" in report.notes[-1]
    assert report.multi_agent.budget_success_rate_possible_trips == 1
    path = ev.save_report(report, tmp_path)
    assert "NOT the single-AI-prompt comparison" in path.read_text(encoding="utf-8")
    assert json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))["mode"] == "mock"
    assert not (tmp_path / "test.db").exists()  # the evaluation never opens the database


def test_live_comparison_uses_one_prompt_as_baseline(settings, data, fake_llm):
    server = fake_llm("good")
    live = dataclasses.replace(settings, llm_mode="live", llm_provider="groq", llm_model="test-model",
                               llm_api_key="k", groq_base_url=server.url)
    report = EvaluationService(live, data).run(data.sample_trips[:1])
    assert report.baseline_name == "Single AI prompt" and report.model == "groq/test-model"
    # the fake single prompt invents IDs, and the metrics must show that
    assert report.cases[0].baseline.selection_validity == 0
    assert report.cases[0].multi_agent.selection_validity == 1


def test_live_evaluation_needs_a_key(settings, data):
    with pytest.raises(ValueError, match="API key"):
        EvaluationService(dataclasses.replace(settings, llm_mode="live"), data)
