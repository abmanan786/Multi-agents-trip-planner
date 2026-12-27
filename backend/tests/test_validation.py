"""Request validation and dataset validation."""

import json
import shutil
from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.exceptions import AgentOutputError, DatasetError
from app.schemas import TransportHotelChoice
from app.utils.data_loader import TravelData
from app.utils.itinerary import feasible_routes, fitting_slots
from app.utils.json_parser import parse_model
from app.utils.validators import DESTINATIONS, ORIGINS, today


# ------------------------------------------------------------ requests
def test_valid_request_is_normalised(make_request):
    request = make_request(origin="  LAHORE ", to="hunza")
    assert (request.from_, request.to) == ("lahore", "hunza")


@pytest.mark.parametrize("field, value", [
    ("from", "Quetta"), ("from", ""), ("to", "Paris"), ("to", "lahore"),
    ("start_date", "2020-01-01"), ("start_date", "2027-02-30"), ("start_date", "tomorrow"),
    ("start_date", (today() + timedelta(days=5000)).isoformat()),
    ("days", 1), ("days", 11), ("days", 2.5), ("travelers", 0), ("travelers", 11),
    ("budget", 0), ("budget", -5), ("budget", "many"), ("style", "luxury"),
    ("interests", []), ("interests", ["gaming"]), ("interests", ["food", "food"]),
    ("interests", ["food", "nature", "culture", "family", "shopping"]), ("unknown", 1),
])
def test_invalid_values_get_a_clear_422(client, body, field, value):
    response = client.post("/api/plan", json={**body, field: value})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error" and error["details"][0]["message"]
    assert client.get("/api/plans").json() == []  # nothing was saved


@pytest.mark.parametrize("field", ["from", "to", "start_date", "days", "travelers", "budget", "style", "interests"])
def test_missing_fields_are_named(client, body, field):
    del body[field]
    details = client.post("/api/plan", json=body).json()["error"]["details"]
    assert [d["field"] for d in details] == [field]


@pytest.mark.parametrize("content", [b"", b"{broken", b"[]"])
def test_empty_or_broken_body(client, content):
    response = client.post("/api/plan", content=content, headers={"Content-Type": "application/json"})
    assert response.status_code == 422


# ------------------------------------------------------------ datasets
def test_datasets_cover_everything(data):
    assert set(data.destinations) == set(DESTINATIONS)
    for destination in DESTINATIONS:
        assert len(data.hotels_for(destination)) >= 3
        places = data.places_for(destination)
        assert len(places) >= 6 and sum(p.entry_fee == 0 for p in places) >= 2
        assert all(fitting_slots(p) for p in places), "every place must fit at least one slot"
        assert all("Fictional" in h.name for h in data.hotels_for(destination))
        for item in [*places, *data.hotels_for(destination)]:  # coordinates are near the destination
            centre = data.destinations[destination]
            assert abs(item.latitude - centre.latitude) < 0.6 and abs(item.longitude - centre.longitude) < 0.6
    assert {r.mode for r in data.routes.values()} == {"bus", "car", "flight", "train"}


def test_every_trip_has_a_route_even_for_two_days(data):
    for origin in ORIGINS:
        for destination in DESTINATIONS:
            if origin != destination:
                assert feasible_routes(data.routes_between(origin, destination), 2)


def test_sample_trips_are_valid_requests(data):
    assert {s.id for s in data.sample_trips} == {
        "low_budget", "medium_budget", "high_budget", "family", "adventure", "nature"}
    for sample in [*data.sample_trips, *data.evaluation_trips]:
        assert data.build_request(sample).start_date >= today()


@pytest.fixture
def broken_data(data, tmp_path):
    """Copy of the datasets that a test may damage. The real files are never touched."""
    folder = tmp_path / "data"
    shutil.copytree(data.data_dir, folder)
    return folder


def edit(folder, name, change):
    rows = json.loads((folder / name).read_text(encoding="utf-8"))
    change(rows)
    (folder / name).write_text(json.dumps(rows), encoding="utf-8")


@pytest.mark.parametrize("name, change", [
    ("hotels.json", lambda r: r[0].update(destination_id="atlantis")),
    ("hotels.json", lambda r: r[0].update(price_per_night=-1)),
    ("hotels.json", lambda r: r.pop(0)),
    ("places.json", lambda r: r.append(r[0])),
    ("places.json", lambda r: r[0].update(latitude=99)),
    ("routes.json", lambda r: r[0].update({"from": "atlantis"})),
    ("weather.json", lambda r: r.pop()),
])
def test_broken_datasets_are_rejected(broken_data, name, change):
    edit(broken_data, name, change)
    with pytest.raises(DatasetError):
        TravelData(broken_data)


def test_missing_or_unreadable_dataset(broken_data):
    (broken_data / "routes.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(DatasetError, match="routes.json is not valid JSON"):
        TravelData(broken_data)
    (broken_data / "routes.json").unlink()
    with pytest.raises(DatasetError, match="routes.json is missing"):
        TravelData(broken_data)


# ------------------------------------------------------------ AI text -> JSON
def test_json_parser_accepts_markdown_and_rejects_bad_answers():
    good = 'Here you go {ok}:\n```json\n{"route_id": "a", "hotel_id": "b", "reason": "cheap"}\n```'
    assert parse_model(good, TransportHotelChoice).route_id == "a"
    with pytest.raises(AgentOutputError, match="valid JSON"):
        parse_model("no json here", TransportHotelChoice)
    with pytest.raises(AgentOutputError, match="hotel_id"):
        parse_model('{"route_id": "a", "reason": "cheap"}', TransportHotelChoice)
