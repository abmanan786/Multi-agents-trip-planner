"""All endpoints, SSE, persistence and error handling."""

import asyncio
import json
import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app.api.events import stream_events
from app.main import create_app
from app.models import AgentProgress, Base, PlanEvent, PlanResult, Trip
from app.planner import TripPlanner
from tests.conftest import create_and_wait, wait_until_finished


def read_sse(text: str) -> list[dict]:
    """Split an SSE body into events."""
    events = []
    for block in text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if not line.startswith(":"))
        if fields:
            data = json.loads(fields["data"])
            assert (str(data["id"]), data["event_type"]) == (fields["id"], fields["event"])
            events.append({"event": fields["event"], **data})
    return events


class BlockedPlanner(TripPlanner):
    """Waits before planning, so tests can act while a plan is running."""

    def __init__(self, *args):
        super().__init__(*args)
        self.release = threading.Event()

    def create_plan(self, plan_id, request, progress, created_at=None):
        progress.set_stage("analysing_request", 5)
        progress.agent_started("coordinator", "Analysing")
        self.release.wait(10)
        return super().create_plan(plan_id, request, progress, created_at)


class BrokenPlanner(TripPlanner):
    def create_plan(self, *args, **kwargs):
        args[2].agent_started("coordinator", "Analysing")
        raise RuntimeError("secret internal detail")


# ------------------------------------------------------------ simple endpoints
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok" and response.json()["llm_mode"] == "mock"


def test_options(client):
    options = client.get("/api/options").json()
    assert [o["id"] for o in options["origins"]] == ["lahore", "islamabad", "karachi"]
    assert len(options["destinations"]) == 7 and len(options["interests"]) == 7
    assert options["travel_styles"] == ["budget", "balanced", "comfort"]
    assert options["days"] == {"min": 2, "max": 10} and options["travelers"] == {"min": 1, "max": 10}


def test_sample_trips_from_options_can_be_submitted(client):
    for sample in client.get("/api/options").json()["sample_trips"]:
        assert create_and_wait(client, sample["request"])["status"] == "completed"


# ------------------------------------------------------------ plan life cycle
def test_create_and_read_plan(client, body):
    plan = create_and_wait(client, body)
    assert plan["status"] == "completed" and plan["progress_percent"] == 100 and plan["error"] is None
    assert len(plan["completed_agents"]) == 5
    result = plan["result"]
    required = {"plan_id", "status", "title", "summary", "assumptions", "travel_tips", "hotel", "transport", "days",
                "weather", "packing_list", "budget", "agents", "created_at", "map_points"}
    assert required <= set(result) and result["plan_id"] == plan["plan_id"]
    assert isinstance(result["budget"]["total_cost"], int)  # money is a JSON number, not text
    activity = result["days"][1]["morning"]
    assert {"place_id", "place_name", "category", "estimated_duration_hours", "entry_fee", "latitude",
            "longitude"} <= set(activity)
    assert len(result["map_points"]) == 1 + sum(
        d[s]["type"] == "activity" for d in result["days"] for s in ("morning", "afternoon", "evening"))


def test_list_and_delete(client, body):
    first = create_and_wait(client, body)["plan_id"]
    second = create_and_wait(client, {**body, "to": "Swat"})["plan_id"]
    items = client.get("/api/plans").json()
    assert [i["plan_id"] for i in items] == [second, first]
    assert {"title", "from", "to", "start_date", "total_cost", "within_budget", "status", "created_at"} <= set(items[0])
    assert client.delete(f"/api/plans/{first}").status_code == 200
    assert client.get(f"/api/plans/{first}").status_code == 404
    assert [i["plan_id"] for i in client.get("/api/plans").json()] == [second]
    # the related rows are gone as well
    with client.app.state.database.session() as session:
        for table in (AgentProgress, PlanEvent, PlanResult):
            assert session.scalar(select(func.count()).select_from(table).where(table.trip_id == first)) == 0


@pytest.mark.parametrize("method, path", [
    ("get", "/api/plans/unknown"), ("delete", "/api/plans/unknown"), ("get", "/api/plans/unknown/events")])
def test_unknown_plan_id(client, method, path):
    response = getattr(client, method)(path)
    assert response.status_code == 404 and response.json()["error"]["code"] == "plan_not_found"


def test_trips_survive_a_restart(settings, body):
    with TestClient(create_app(settings)) as client:
        before = create_and_wait(client, body)
    with TestClient(create_app(settings)) as client:  # new app, same database file
        assert client.get(f"/api/plans/{before['plan_id']}").json() == before


def test_old_saved_trip_can_still_be_opened(client, body):
    """A trip whose date has passed must not be rejected when it is read again."""
    plan_id = create_and_wait(client, body)["plan_id"]
    with client.app.state.database.session() as session:
        row = session.get(PlanResult, plan_id)
        row.data = {**row.data, "request": {**row.data["request"], "start_date": "2020-01-01"}}
    assert client.get(f"/api/plans/{plan_id}").status_code == 200


# ------------------------------------------------------------ SSE
def test_sse_and_polling_agree(client, body):
    plan_id = client.post("/api/plan", json=body).json()["plan_id"]
    response = client.get(f"/api/plans/{plan_id}/events")
    assert response.headers["content-type"].startswith("text/event-stream")
    events = read_sse(response.text)
    names = [e["event"] for e in events]
    assert names[0] == "plan_started" and names[-1] == "plan_completed"
    assert "optimization_started" in names
    assert {e["agent"] for e in events if e["event"] == "agent_completed"} == {
        "coordinator", "transport_hotel", "activities", "weather", "budget"}
    assert all({"event_type", "plan_id", "status", "message", "timestamp"} <= set(e) for e in events)
    assert client.get(f"/api/plans/{plan_id}").json()["progress_percent"] == events[-1]["progress_percent"]


def test_sse_resumes_and_then_stops_reconnecting(client, body):
    plan_id = create_and_wait(client, body)["plan_id"]
    url = f"/api/plans/{plan_id}/events"
    events = read_sse(client.get(url).text)
    rest = read_sse(client.get(url, headers={"Last-Event-ID": str(events[3]["id"])}).text)
    assert rest == events[4:]
    assert client.get(url, headers={"Last-Event-ID": str(events[-1]["id"])}).status_code == 204


def test_sse_stops_when_client_disconnects(settings, data, body):
    planner = BlockedPlanner(settings, data)
    with TestClient(create_app(settings, planner)) as client:
        plan_id = client.post("/api/plan", json=body).json()["plan_id"]

        class LeavingClient:
            checks = 0

            async def is_disconnected(self):
                self.checks += 1
                return self.checks > 2

        async def collect():
            return [e async for e in stream_events(LeavingClient(), client.app.state.trips, plan_id, 0)]

        asyncio.run(asyncio.wait_for(collect(), 5))  # ends although the plan is still running
        assert client.app.state.database.engine.pool.checkedout() == 0  # no open session is left
        planner.release.set()
        assert wait_until_finished(client, plan_id)["status"] == "completed"


# ------------------------------------------------------------ problems during planning
def test_delete_while_running(settings, data, body):
    planner = BlockedPlanner(settings, data)
    with TestClient(create_app(settings, planner)) as client:
        plan_id = client.post("/api/plan", json=body).json()["plan_id"]
        assert client.get(f"/api/plans/{plan_id}").json()["result"] is None
        assert client.delete(f"/api/plans/{plan_id}").status_code == 200
        planner.release.set()
    with TestClient(create_app(settings)) as client:  # shutdown waited for the job: nothing came back
        assert client.get("/api/plans").json() == []


def test_failure_is_reported_without_internal_details(settings, data, body):
    with TestClient(create_app(settings, BrokenPlanner(settings, data))) as client:
        plan = create_and_wait(client, body)
        assert plan["status"] == "failed" and plan["result"] is None
        assert "secret" not in json.dumps(plan) and plan["error"]
        assert plan["agents"][0]["status"] == "failed"
        events = read_sse(client.get(f"/api/plans/{plan['plan_id']}/events").text)
        assert events[-1]["event"] == "plan_failed"


def test_interrupted_plan_is_marked_failed_after_restart(settings, body):
    app = create_app(settings)
    with TestClient(app) as client:
        plan_id = create_and_wait(client, body)["plan_id"]
        with app.state.database.session() as session:
            session.get(Trip, plan_id).status = "running"  # as if the server had crashed
    with TestClient(create_app(settings)) as client:
        plan = client.get(f"/api/plans/{plan_id}").json()
        assert plan["status"] == "failed" and "restarted" in plan["error"]


def test_database_error_is_hidden(client, monkeypatch):
    def fail():
        raise OperationalError("SELECT secret_column", {}, Exception("disk"))
    monkeypatch.setattr(client.app.state.trips, "list_all", fail)
    response = client.get("/api/plans")
    assert response.status_code == 500 and response.json()["error"]["code"] == "database_error"
    assert "secret_column" not in response.text


def test_cors_allows_the_react_dev_server(client):
    headers = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"}
    assert client.options("/api/plan", headers=headers).headers["access-control-allow-origin"] == headers["Origin"]


def test_tests_use_their_own_database(client, settings):
    assert "tripmind.db" not in str(client.app.state.database.engine.url)
    assert set(Base.metadata.tables) == {"trips", "agent_progress", "plan_events", "plan_results"}
