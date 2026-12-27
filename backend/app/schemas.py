"""Pydantic schemas: datasets, API requests, agent outputs and API responses."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal

from pydantic import (
    BaseModel, ConfigDict, Field, PlainSerializer, field_validator, model_validator,
)

from app.utils import validators as v

# Decimal is exact inside Python; in JSON it becomes a plain number (80000 or 80000.5).
Money = Annotated[
    Decimal,
    PlainSerializer(lambda d: int(d) if d == d.to_integral_value() else float(d),
                    return_type=int | float, when_used="json"),
]

Style = Literal["budget", "balanced", "comfort"]
Tier = Literal["budget", "standard", "luxury"]
Category = Literal["nature", "adventure", "culture", "food", "relaxation", "shopping", "family"]
Slot = Literal["morning", "afternoon", "evening"]
AgentName = Literal["coordinator", "transport_hotel", "activities", "weather", "budget"]


class PlanStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Strict(BaseModel):
    """Base model that rejects unknown fields (catches typing mistakes early)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# ---------------------------------------------------------------- datasets
class FoodRates(Strict):
    budget: Decimal = Field(gt=0)
    balanced: Decimal = Field(gt=0)
    comfort: Decimal = Field(gt=0)


class MonthTemperature(Strict):
    min_c: float
    max_c: float


class Destination(Strict):
    id: str
    name: str
    latitude: float = Field(ge=23, le=38)     # Pakistan's latitude range
    longitude: float = Field(ge=60, le=78)    # Pakistan's longitude range
    food_rates: FoodRates
    local_transport_per_day: Decimal = Field(gt=0)
    weather_info: str
    monthly_temperatures: dict[int, MonthTemperature]
    monthly_rainfall_mm: dict[int, float]
    best_months: list[int]
    difficult_months: list[int] = []

    @model_validator(mode="after")
    def _all_months(self):
        months = set(range(1, 13))
        if set(self.monthly_temperatures) != months or set(self.monthly_rainfall_mm) != months:
            raise ValueError("monthly data must cover months 1-12")
        return self


class Hotel(Strict):
    id: str
    destination_id: str
    name: str
    tier: Tier
    price_per_night: Decimal = Field(gt=0)
    rating: float = Field(ge=0, le=5)
    latitude: float = Field(ge=23, le=38)
    longitude: float = Field(ge=60, le=78)


class OpeningHours(Strict):
    open: str = Field(pattern=r"^\d{2}:\d{2}$")
    close: str = Field(pattern=r"^\d{2}:\d{2}$")


class Place(Strict):
    id: str
    destination_id: str
    name: str
    category: Category
    entry_fee: Decimal = Field(ge=0)
    opening_hours: OpeningHours
    duration_hours: float = Field(gt=0, le=3.5)
    latitude: float = Field(ge=23, le=38)
    longitude: float = Field(ge=60, le=78)


class Route(Strict):
    id: str
    from_: str = Field(alias="from")
    to: str
    mode: Literal["bus", "car", "flight", "train"]
    price_per_person: Decimal = Field(gt=0)
    estimated_hours: float = Field(gt=0)


class MonthWeather(Strict):
    condition: str
    rainy_days: int = Field(ge=0, le=31)
    snow_possible: bool


class SeasonNote(Strict):
    season: str
    months: list[int]
    note: str


class DestinationWeather(Strict):
    destination_id: str
    data_type: str
    months: dict[int, MonthWeather]
    seasons: list[SeasonNote]


# ---------------------------------------------------------------- API request
class TripRequest(Strict):
    """Body of POST /api/plan. City names are accepted in any letter case."""

    model_config = ConfigDict(
        extra="forbid", populate_by_name=True,
        json_schema_extra={"example": {
            "from": "Lahore", "to": "Hunza", "start_date": "2027-01-10", "days": 5,
            "travelers": 2, "budget": 80000, "style": "balanced",
            "interests": ["adventure", "nature"]}},
    )

    from_: str = Field(alias="from", description="Lahore, Islamabad or Karachi")
    to: str = Field(description="One of the seven destinations")
    start_date: date
    days: int = Field(ge=v.MIN_DAYS, le=v.MAX_DAYS)
    travelers: int = Field(ge=v.MIN_TRAVELERS, le=v.MAX_TRAVELERS)
    budget: Money = Field(gt=0, le=100_000_000, decimal_places=2, description="Total budget in PKR")
    style: Style
    interests: list[Category] = Field(min_length=1, max_length=4)

    _city = field_validator("from_", "to")(v.normalise_city)
    _date = field_validator("start_date")(v.check_start_date)
    _interests = field_validator("interests")(v.check_unique)

    @model_validator(mode="after")
    def _different_cities(self):
        if self.from_ == self.to:
            raise ValueError("Starting city and destination must be different")
        return self


class SampleTrip(Strict):
    """Sample request. start_in_days keeps the sample valid on any date."""

    id: str
    label: str
    start_in_days: int = Field(ge=0)
    request: dict


# ---------------------------------------------------------------- agent outputs
class AgentOutput(BaseModel):
    """Extra keys from the AI are ignored; missing or wrong keys are rejected."""

    model_config = ConfigDict(extra="ignore")


class TripBrief(AgentOutput):
    trip_focus: str = Field(min_length=5, max_length=400)
    transport_hotel_instructions: str = Field(min_length=5, max_length=500)
    activities_instructions: str = Field(min_length=5, max_length=500)
    weather_instructions: str = Field(min_length=5, max_length=500)
    budget_instructions: str = Field(min_length=5, max_length=500)


class TransportHotelChoice(AgentOutput):
    route_id: str
    hotel_id: str
    reason: str = Field(min_length=5, max_length=500)


class DaySelection(AgentOutput):
    day: int = Field(ge=1)
    morning: str | None = None
    afternoon: str | None = None
    evening: str | None = None


class ItineraryChoice(AgentOutput):
    days: list[DaySelection] = Field(min_length=1)
    reason: str = Field(min_length=5, max_length=500)


class WeatherAdvice(AgentOutput):
    summary: str = Field(min_length=10, max_length=600)
    packing_list: list[str] = Field(min_length=3, max_length=20)
    travel_tips: list[str] = Field(min_length=1, max_length=8)


class BudgetReview(AgentOutput):
    verdict: Literal["within_budget", "over_budget"]
    explanation: str = Field(min_length=10, max_length=700)
    revision_requests: list[str] = Field(default=[], max_length=6)


class CheaperOption(AgentOutput):
    option_id: str
    reason: str = Field(min_length=3, max_length=400)


class Replacement(AgentOutput):
    place_id: str
    replacement_id: str


class ReplacementPlan(AgentOutput):
    replacements: list[Replacement]


class FinalSummary(AgentOutput):
    title: str = Field(min_length=5, max_length=120)
    summary: str = Field(min_length=20, max_length=1000)
    travel_tips: list[str] = Field(min_length=1, max_length=8)


class SinglePromptPlan(AgentOutput):
    """Answer of the single-prompt baseline used only by the evaluation."""

    route_id: str
    hotel_id: str
    food_tier: Style
    days: list[DaySelection]


# ---------------------------------------------------------------- final plan
class BudgetBreakdown(Strict):
    hotel_cost: Money
    transport_cost: Money
    food_cost: Money
    local_transport_cost: Money
    activities_cost: Money
    buffer_cost: Money
    total_cost: Money
    cost_per_person: Money
    budget: Money
    within_budget: bool
    shortfall: Money


class BudgetReport(BudgetBreakdown):
    """The calculation plus everything that explains it."""

    currency: Literal["PKR"] = "PKR"
    nights: int
    rooms: int
    food_tier: Style
    target_shares: dict[str, Money]
    minimum_estimated_budget: Money
    explanation: str
    optimization_rounds: int = Field(ge=0, le=3)
    optimization_steps: list["OptimizationStep"] = []


class OptimizationStep(Strict):
    round: int
    action: Literal["hotel", "transport", "activity", "food"]
    change: str
    total_before: Money
    total_after: Money


class HotelOut(Hotel):
    price_per_night: Money
    nights: int
    rooms: int
    total_cost: Money
    is_sample: Literal[True] = True


class TransportOut(Route):
    price_per_person: Money
    round_trip_cost: Money
    outbound_departure: datetime
    outbound_arrival: datetime
    return_departure: datetime
    return_arrival: datetime
    is_sample: Literal[True] = True


class ActivityOut(Strict):
    """One slot of a day. Place fields are null for travel and free-time slots."""

    slot: Slot
    type: Literal["activity", "travel", "free_time"]
    start_time: str
    end_time: str
    place_id: str | None = None
    place_name: str
    category: Category | None = None
    estimated_duration_hours: float | None = None
    entry_fee: Money = Decimal(0)
    entry_fee_total: Money = Decimal(0)
    latitude: float | None = None
    longitude: float | None = None


class DayOut(Strict):
    day: int
    date: date
    morning: ActivityOut
    afternoon: ActivityOut
    evening: ActivityOut


class DailyWeather(Strict):
    date: date
    min_temp_c: float
    max_temp_c: float
    rain_chance_percent: int = Field(ge=0, le=100)
    rainfall_mm: float = Field(ge=0)
    condition: str


class WeatherData(Strict):
    source: Literal["local_monthly_estimate", "open_meteo_forecast"]
    is_estimated: Literal[True] = True
    note: str
    season_note: str
    daily: list[DailyWeather]


class WeatherOut(WeatherData):
    summary: str


class MapPoint(Strict):
    id: str
    name: str
    type: Literal["hotel", "place"]
    latitude: float
    longitude: float


class AgentState(Strict):
    name: AgentName
    label: str
    status: Literal["idle", "working", "done", "failed"] = "idle"
    message: str = ""
    # "ai" = answer came from the LLM, "rules" = rule-based logic was used
    source: Literal["ai", "rules"] | None = None


class PlanResultOut(Strict):
    plan_id: str
    status: Literal["completed"] = "completed"
    title: str
    summary: str
    request: TripRequest
    assumptions: list[str]
    travel_tips: list[str]
    hotel: HotelOut
    transport: TransportOut
    days: list[DayOut]
    weather: WeatherOut
    packing_list: list[str]
    budget: BudgetReport
    map_points: list[MapPoint]
    agents: list[AgentState]
    planning_mode: Literal["mock", "live"]
    fallback_used: bool
    generation_seconds: float
    created_at: datetime


# ---------------------------------------------------------------- API responses
class PlanCreated(Strict):
    plan_id: str
    status: PlanStatus
    message: str


class PlanStatusOut(Strict):
    plan_id: str
    status: PlanStatus
    stage: str
    progress_percent: int
    agents: list[AgentState]
    completed_agents: list[AgentName]
    result: PlanResultOut | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class PlanListItem(Strict):
    plan_id: str
    title: str
    from_: str = Field(alias="from")
    to: str
    start_date: date
    days: int
    travelers: int
    budget: Money
    total_cost: Money | None
    within_budget: bool | None
    status: PlanStatus
    created_at: datetime


class MessageOut(Strict):
    message: str


class ProgressEvent(Strict):
    """One progress event. SSE sends exactly these fields as JSON."""

    id: int
    event_type: Literal[
        "plan_started", "agent_started", "agent_progress", "agent_completed",
        "optimization_started", "optimization_round", "plan_completed", "plan_failed",
    ]
    plan_id: str
    agent: AgentName | None = None
    status: str
    message: str
    progress_percent: int
    timestamp: datetime
