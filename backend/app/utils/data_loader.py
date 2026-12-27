"""Loads the JSON datasets, checks them and answers look-ups."""

import json
from datetime import timedelta
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.exceptions import DatasetError
from app.schemas import Destination, DestinationWeather, Hotel, Place, Route, SampleTrip, TripRequest
from app.utils.validators import DESTINATIONS, ORIGINS, today

T = TypeVar("T", bound=BaseModel)
TIER_ORDER = {"budget": 0, "standard": 1, "luxury": 2}


class TravelData:
    """In-memory, read-only copy of all travel datasets."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.destinations = {d.id: d for d in self._load("destinations.json", Destination)}
        self.hotels = {h.id: h for h in self._load("hotels.json", Hotel)}
        self.places = {p.id: p for p in self._load("places.json", Place)}
        self.routes = {r.id: r for r in self._load("routes.json", Route)}
        self.weather = {w.destination_id: w for w in self._load("weather.json", DestinationWeather)}
        self.sample_trips = self._load("sample_trips.json", SampleTrip)
        self.evaluation_trips = self._load("evaluation_trips.json", SampleTrip)
        self._check_consistency()

    def _load(self, filename: str, schema: type[T]) -> list[T]:
        path = self.data_dir / filename
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            items = [schema.model_validate(row) for row in rows]
        except FileNotFoundError as exc:
            raise DatasetError(f"Dataset {filename} is missing") from exc
        except (json.JSONDecodeError, TypeError) as exc:
            raise DatasetError(f"Dataset {filename} is not valid JSON") from exc
        except ValidationError as exc:
            first = exc.errors()[0]
            raise DatasetError(f"Dataset {filename} has an invalid record: {first['loc']} {first['msg']}") from exc
        ids = [getattr(i, "id", None) or getattr(i, "destination_id") for i in items]
        if len(ids) != len(set(ids)):
            raise DatasetError(f"Dataset {filename} contains duplicate IDs")
        return items

    def _check_consistency(self) -> None:
        """Cross-file checks: every reference exists and every destination is complete."""
        if set(self.destinations) != set(DESTINATIONS) or set(self.weather) != set(DESTINATIONS):
            raise DatasetError("destinations.json and weather.json must cover all seven destinations")
        for item in [*self.hotels.values(), *self.places.values()]:
            if item.destination_id not in self.destinations:
                raise DatasetError(f"{item.id} refers to an unknown destination")
        for route in self.routes.values():
            if route.from_ not in ORIGINS or route.to not in self.destinations or route.from_ == route.to:
                raise DatasetError(f"{route.id} has an invalid origin or destination")
        for dest in DESTINATIONS:
            if {h.tier for h in self.hotels_for(dest)} != set(TIER_ORDER):
                raise DatasetError(f"{dest} needs a budget, a standard and a luxury hotel")
            places = self.places_for(dest)
            if len(places) < 6 or sum(p.entry_fee == 0 for p in places) < 2:
                raise DatasetError(f"{dest} needs at least 6 places, 2 of them free")
            for origin in ORIGINS:
                if origin != dest and not self.routes_between(origin, dest):
                    raise DatasetError(f"No route from {origin} to {dest}")

    # ------------------------------------------------------------ look-ups
    def hotels_for(self, destination_id: str) -> list[Hotel]:
        """Hotels of a destination, cheapest first."""
        found = [h for h in self.hotels.values() if h.destination_id == destination_id]
        return sorted(found, key=lambda h: h.price_per_night)

    def places_for(self, destination_id: str) -> list[Place]:
        return [p for p in self.places.values() if p.destination_id == destination_id]

    def routes_between(self, origin: str, destination: str) -> list[Route]:
        """Routes for a city pair, cheapest first."""
        found = [r for r in self.routes.values() if r.from_ == origin and r.to == destination]
        return sorted(found, key=lambda r: r.price_per_person)

    def build_request(self, sample: SampleTrip) -> TripRequest:
        """Convert a sample trip into a real request with a future start date."""
        start = today() + timedelta(days=sample.start_in_days)
        return TripRequest.model_validate({**sample.request, "start_date": start})
