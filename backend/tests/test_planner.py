"""Planning workflow in mock mode, budget optimisation and weather."""

from datetime import timedelta

import httpx
import pytest

from app.config import Settings
from app.services.budget_service import MAX_ROUNDS
from app.services.progress import ProgressTracker
from app.services.weather_service import WeatherService
from app.utils.itinerary import SLOTS, activity_times, available_slots, itinerary_problems
from app.utils.validators import DESTINATIONS, ORIGINS, today

SMALLEST = {"style": "comfort", "interests": ["food", "adventure"]}


def itinerary_of(plan) -> dict:
    return {(d.day, s): getattr(d, s).place_id for d in plan.days for s in SLOTS if getattr(d, s).place_id}


def test_five_agents_run_in_order(planner, make_request):
    progress = ProgressTracker()
    plan = planner.create_plan("p1", make_request(), progress)
    started = [e["agent"] for e in progress.events if e["event_type"] == "agent_started"]
    assert started == ["coordinator", "transport_hotel", "activities", "weather", "budget"]
    assert len(plan.agents) == 5 and all(a.status == "done" for a in plan.agents)
    percents = [e["progress_percent"] for e in progress.events]
    assert percents == sorted(percents)


@pytest.mark.parametrize("destination", DESTINATIONS)
@pytest.mark.parametrize("days, travelers, budget, style", [
    (2, 1, 30000, "budget"), (5, 3, 150000, "balanced"), (10, 10, 900000, "comfort"), (6, 2, 100, "comfort")])
def test_rules_hold_for_every_city_pair(planner, data, make_request, destination, days, travelers, budget, style):
    """Properties that must be true for any plan, checked for every origin and destination."""
    for origin in ORIGINS:
        if origin == destination:
            continue
        request = make_request(origin=origin, to=destination, days=days, travelers=travelers,
                               budget=budget, style=style)
        plan = planner.create_plan("p", request, ProgressTracker())
        b, itinerary = plan.budget, itinerary_of(plan)
        slots = available_slots(data.routes[plan.transport.id], days)
        assert itinerary_problems(itinerary, data.places, destination, slots) == []
        # total is the sum of its parts, and the budget flag tells the truth
        assert b.total_cost == (b.hotel_cost + b.transport_cost + b.food_cost + b.local_transport_cost
                                + b.activities_cost + b.buffer_cost)
        assert b.within_budget == (b.total_cost <= budget)
        assert b.shortfall == max(b.total_cost - budget, 0)
        assert b.optimization_rounds <= MAX_ROUNDS
        # a plan that stays over budget has reached the real minimum
        if not b.within_budget:
            assert b.total_cost == b.minimum_estimated_budget > budget
        else:
            assert b.minimum_estimated_budget <= budget
        assert len(plan.days) == len(plan.weather.daily) == days
        assert plan.transport.outbound_arrival < plan.transport.return_departure


def test_long_trip_has_an_activity_on_every_usable_day(planner, data, make_request):
    """Regression test: long Lahore trips once ended with empty days."""
    for days in (9, 10):
        request = make_request(origin="Islamabad", to="Lahore", days=days, budget=900000, interests=["culture"])
        plan = planner.create_plan("p", request, ProgressTracker())
        usable = {d for d, _ in available_slots(data.routes[plan.transport.id], days)}
        assert {d for d, _ in itinerary_of(plan)} == usable


def test_activity_times_respect_opening_hours(planner, data, make_request):
    plan = planner.create_plan("p", make_request(), ProgressTracker())
    for day in plan.days:
        for slot in SLOTS:
            activity = getattr(day, slot)
            if activity.type == "activity":
                hours = data.places[activity.place_id].opening_hours
                assert hours.open <= activity.start_time < activity.end_time <= hours.close
                assert activity_times(data.places[activity.place_id], slot)


def test_optimisation_order_and_recalculation(planner, make_request):
    """A comfort trip with a small budget needs every type of saving."""
    request = make_request(budget=64000, **SMALLEST)
    progress = ProgressTracker()
    b = planner.create_plan("p", request, progress).budget
    assert b.within_budget and 1 < b.optimization_rounds <= 3
    order = ["hotel", "transport", "activity", "food"]
    for number in range(1, b.optimization_rounds + 1):
        actions = [order.index(s.action) for s in b.optimization_steps if s.round == number]
        assert actions == sorted(actions)
    for before, after in zip(b.optimization_steps, b.optimization_steps[1:]):
        assert before.total_after == after.total_before
    assert b.optimization_steps[-1].total_after == b.total_cost
    assert "optimization_started" in [e["event_type"] for e in progress.events]


def test_no_optimisation_when_budget_is_enough(planner, make_request):
    b = planner.create_plan("p", make_request(budget=900000), ProgressTracker()).budget
    assert b.within_budget and b.optimization_rounds == 0 and b.optimization_steps == []


def test_impossible_budget_is_reported_honestly(planner, make_request):
    plan = planner.create_plan("p", make_request(to="Skardu", days=6, budget=15000), ProgressTracker())
    b = plan.budget
    assert not b.within_budget and b.shortfall == b.total_cost - 15000
    assert f"{b.minimum_estimated_budget:,.0f}" in b.explanation
    assert "above your budget" in plan.summary


def test_season_warning_for_closed_road(planner, make_request):
    year = today().year + 1
    winter = planner.create_plan("p", make_request(to="Naran", start_date=f"{year}-01-10"), ProgressTracker())
    summer = planner.create_plan("p", make_request(to="Naran", start_date=f"{year}-07-10"), ProgressTracker())
    assert "snow" in winter.travel_tips[0]
    assert not any("road is open" in tip for tip in summer.travel_tips)


# ------------------------------------------------------------ weather
def weather_with(data, handler):
    return WeatherService(data, "open_meteo", httpx.Client(transport=httpx.MockTransport(handler)))


def test_local_weather_is_labelled_as_estimate(data):
    weather = WeatherService(data).get_weather(data.destinations["murree"], today(), 3)
    assert weather.source == "local_monthly_estimate" and weather.is_estimated
    assert "not a real-time" in weather.note and len(weather.daily) == 3


def test_open_meteo_answer_is_used(data):
    def handler(request):
        start = today()
        return httpx.Response(200, json={"daily": {
            "time": [(start + timedelta(days=i)).isoformat() for i in range(2)],
            "temperature_2m_max": [10.5, 11], "temperature_2m_min": [1, 2],
            "precipitation_sum": [0, 4.2], "precipitation_probability_max": [None, 80]}})
    weather = weather_with(data, handler).get_weather(data.destinations["swat"], today(), 2)
    assert weather.source == "open_meteo_forecast"
    assert [d.rain_chance_percent for d in weather.daily] == [0, 80]


@pytest.mark.parametrize("handler", [
    lambda r: httpx.Response(500), lambda r: httpx.Response(200, json={"error": True}),
    lambda r: (_ for _ in ()).throw(httpx.ConnectError("offline"))])
def test_open_meteo_problem_falls_back_to_local(data, handler):
    weather = weather_with(data, handler).get_weather(data.destinations["swat"], today(), 2)
    assert weather.source == "local_monthly_estimate"


def test_open_meteo_is_not_called_for_far_dates(data):
    def handler(request):
        raise AssertionError("must not be called")
    start = today() + timedelta(days=100)
    assert weather_with(data, handler).get_weather(
        data.destinations["swat"], start, 2).source == "local_monthly_estimate"


def test_default_settings_are_safe_for_a_demo():
    assert Settings().llm_mode == "mock" and Settings().weather_provider == "local"
    assert "secret-key" not in repr(Settings(llm_api_key="secret-key"))


@pytest.mark.parametrize("destination, days, budget", [("Skardu", 7, 90000), ("Swat", 5, 20000)])
def test_days_stay_filled_after_optimisation(planner, data, make_request, destination, days, budget):
    request = make_request(to=destination, days=days, budget=budget)
    plan = planner.create_plan("p", request, ProgressTracker())
    usable = {d for d, _ in available_slots(data.routes[plan.transport.id], days)}
    assert plan.budget.optimization_rounds == 3
    assert {d for d, _ in itinerary_of(plan)} == usable
