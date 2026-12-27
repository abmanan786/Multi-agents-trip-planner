"""Data shared by the agents while one trip is being planned."""

from dataclasses import dataclass, field
from decimal import Decimal

from app.schemas import Destination, Hotel, Place, Route, TripRequest, WeatherData
from app.utils.itinerary import Itinerary, SlotKey, available_slots


@dataclass(frozen=True)
class PlanContext:
    """Read-only facts: the request and the dataset records that may be used."""

    request: TripRequest
    destination: Destination
    routes: list[Route]      # only routes that leave time for sightseeing, cheapest first
    hotels: list[Hotel]      # cheapest first
    places: dict[str, Place]
    weather: WeatherData
    targets: dict[str, Decimal]
    season_warning: str | None = None


@dataclass
class PlanDraft:
    """The choices made so far. Agents and the optimiser change this object."""

    route: Route
    hotel: Hotel
    food_tier: str
    itinerary: Itinerary = field(default_factory=dict)

    def slots(self, days: int) -> list[SlotKey]:
        return available_slots(self.route, days)
