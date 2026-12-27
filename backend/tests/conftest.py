"""Shared fixtures. Every test gets its own temporary database, never backend/tripmind.db."""

import time
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.planner import TripPlanner
from app.schemas import TripRequest
from app.utils.data_loader import TravelData
from app.utils.validators import today
from tests.fake_llm_server import FakeLLMServer


@pytest.fixture(scope="session")
def data() -> TravelData:
    return TravelData(Settings().data_dir)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}", mock_step_delay=0)


@pytest.fixture
def planner(settings, data) -> TripPlanner:
    return TripPlanner(settings, data)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings), raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def body() -> dict:
    """Valid JSON body of POST /api/plan."""
    return {"from": "Lahore", "to": "Hunza", "start_date": (today() + timedelta(days=30)).isoformat(), "days": 5,
            "travelers": 2, "budget": 80000, "style": "balanced", "interests": ["adventure", "nature"]}


@pytest.fixture
def make_request(body):
    """make_request(budget=15000) -> validated TripRequest with that change."""
    def make(**changes) -> TripRequest:
        values = {**body, **{"from" if k == "origin" else k: v for k, v in changes.items()}}
        return TripRequest.model_validate(values)
    return make


@pytest.fixture
def fake_llm():
    """fake_llm('good') starts a local stand-in for the Groq API."""
    servers = []

    def start(behaviour: str) -> FakeLLMServer:
        servers.append(FakeLLMServer(behaviour))
        return servers[-1]
    yield start
    for server in servers:
        server.close()


def wait_until_finished(client: TestClient, plan_id: str, seconds: float = 20) -> dict:
    """Poll like the frontend does."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        plan = client.get(f"/api/plans/{plan_id}").json()
        if plan["status"] in ("completed", "failed"):
            return plan
        time.sleep(0.02)
    raise AssertionError("The plan did not finish in time")


def create_and_wait(client: TestClient, body: dict) -> dict:
    response = client.post("/api/plan", json=body)
    assert response.status_code == 202, response.text
    return wait_until_finished(client, response.json()["plan_id"])
