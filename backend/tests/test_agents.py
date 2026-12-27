"""Live mode: the real CrewAI agents run against a local fake LLM server."""

import dataclasses

import pytest

from app.agents import EXAMPLES, TravelCrew, build_llm
from app.exceptions import AgentOutputError
from app.planner import TripPlanner
from app.schemas import ItineraryChoice
from app.services.agent_service import AgentService, check_amounts
from app.services.progress import ProgressTracker
from app.utils.itinerary import choice_to_itinerary


@pytest.fixture
def run_live(settings, data, make_request, fake_llm):
    """run_live('quota') -> (plan, fake server)"""
    def run(behaviour: str, **changes):
        server = fake_llm(behaviour)
        live = dataclasses.replace(settings, llm_mode="live", llm_provider="groq", llm_model="test-model",
                                   llm_api_key="test-key", groq_base_url=server.url)
        return TripPlanner(live, data).create_plan("p", make_request(**changes), ProgressTracker()), server
    return run


def sources(plan) -> dict:
    return {a.name: a.source for a in plan.agents}


def test_crew_has_five_real_agents(settings, data, planner, make_request):
    live = dataclasses.replace(settings, llm_mode="live", llm_provider="groq", llm_model="m", llm_api_key="k")
    crew = TravelCrew(live, planner.build_context(make_request()))
    agents = [crew.coordinator, crew.transport_hotel, crew.activities, crew.weather, crew.budget]
    assert len({a.role for a in agents}) == 5
    assert all(a.goal and a.backstory for a in agents)
    assert {t.name for t in crew.transport_hotel.tools} == {"get_available_hotels", "get_available_routes"}


def test_few_shot_examples_match_their_schemas():
    for schema, example in EXAMPLES.items():
        schema.model_validate_json(example)


@pytest.mark.parametrize("provider", ["gemini", "groq"])
def test_provider_is_configurable(settings, provider):
    live = dataclasses.replace(settings, llm_mode="live", llm_provider=provider, llm_model="gemini-test",
                               llm_api_key="k")
    assert provider == "gemini" and "Gemini" in type(build_llm(live)).__name__ or \
        build_llm(live).base_url == settings.groq_base_url


def test_live_plan_uses_ai_and_tools(run_live):
    plan, server = run_live("good")
    assert set(sources(plan).values()) == {"ai"} and not plan.fallback_used
    assert plan.title == "AI test trip" and plan.planning_mode == "live"
    assert server.tools_called == {"get_destination_info", "get_available_hotels", "get_available_routes",
                                   "get_places", "get_trip_weather"}
    # the fake model picks the most expensive options, so optimisation had to run
    assert plan.budget.optimization_rounds >= 1 and plan.budget.within_budget


def test_invalid_first_answer_is_retried(run_live):
    plan, server = run_live("first_bad")
    assert not plan.fallback_used
    assert any("previous answer was rejected" in str(r["messages"]) for r in server.requests)


def test_unknown_hotel_id_is_rejected(run_live, data):
    plan, server = run_live("unknown_ids")
    assert plan.hotel.id in data.hotels
    assert sources(plan)["transport_hotel"] == "rules" and sources(plan)["activities"] == "ai"
    finals = [r for r in server.requests if "Select exactly one route" in str(r["messages"])
              and any(m["role"] == "tool" for m in r["messages"])]
    assert len(finals) == 3  # first attempt + at most two retries


@pytest.mark.parametrize("behaviour, reason", [("bad_json", "invalid"), ("quota", "limit was reached")])
def test_ai_failure_falls_back_to_rules(run_live, behaviour, reason):
    plan, _ = run_live(behaviour)
    assert plan.fallback_used and set(sources(plan).values()) == {"rules"}
    assert reason in plan.assumptions[-1]
    assert plan.budget.within_budget


def test_quota_error_stops_further_ai_calls(run_live):
    _, server = run_live("quota")
    assert not any("Select exactly one route" in str(r["messages"]) for r in server.requests)


def test_live_mode_without_key_still_works(settings, data, make_request):
    live = dataclasses.replace(settings, llm_mode="live")
    plan = TripPlanner(live, data).create_plan("p", make_request(), ProgressTracker())
    assert plan.fallback_used and "not configured" in plan.assumptions[-1]


# ------------------------------------------------------------ answer checks
@pytest.mark.parametrize("days, problem", [
    ([{"day": 2, "morning": "plc_hunza_99"}], "not a place"),
    ([{"day": 2, "morning": "plc_lahore_01"}], "not a place"),
    ([{"day": 2, "morning": "plc_hunza_01", "afternoon": "plc_hunza_01"}], "more than once"),
    ([{"day": 1, "morning": "plc_hunza_01"}], "not at the destination"),
    ([{"day": 2, "evening": "plc_hunza_01"}], "only fits"),
    ([{"day": 2, "morning": "plc_hunza_01"}], "day 3 has no activity"),
])
def test_bad_itineraries_are_rejected(data, days, problem):
    slots = [(d, s) for d in (2, 3) for s in ("morning", "afternoon", "evening")]
    choice = ItineraryChoice(days=days, reason="A test itinerary")
    with pytest.raises(AgentOutputError, match=problem):
        choice_to_itinerary(choice, data.places, "hunza", slots)


def test_invented_amounts_are_rejected():
    check_amounts("Total PKR 74,970 for 5 days in 2027", [74970], {2027})
    with pytest.raises(AgentOutputError, match="60,000"):
        check_amounts("Total only PKR 60,000", [74970], {2027})


def test_mock_mode_never_creates_a_crew(settings, planner, make_request):
    def forbidden(*_):
        raise AssertionError("CrewAI must not start in mock mode")
    service = AgentService(settings, planner.build_context(make_request()), forbidden)
    service.trip_brief()
    assert service.source("coordinator") == "rules"
