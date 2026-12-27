"""Small validation helpers used by the Pydantic schemas and services."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MIN_DAYS, MAX_DAYS = 2, 10
MIN_TRAVELERS, MAX_TRAVELERS = 1, 10
MAX_DAYS_AHEAD = 730

ORIGINS = ("lahore", "islamabad", "karachi")
DESTINATIONS = ("hunza", "skardu", "swat", "naran", "murree", "lahore", "islamabad")


def today() -> date:
    """Current date in Pakistan, whatever time zone the server uses."""
    return datetime.now(ZoneInfo("Asia/Karachi")).date()


def normalise_city(value: str, info) -> str:
    """'  Lahore ' -> 'lahore'; rejects cities outside the dataset."""
    city = value.strip().lower()
    if not city:
        raise ValueError("City cannot be empty")
    is_origin = info.field_name == "from_"
    allowed = ORIGINS if is_origin else DESTINATIONS
    if city not in allowed:
        kind = "starting city" if is_origin else "destination"
        names = ", ".join(c.title() for c in allowed)
        raise ValueError(f"Unknown {kind}. Choose one of: {names}")
    return city


def check_start_date(value: date, info) -> date:
    if (info.context or {}).get("saved"):  # reading an old trip from the database
        return value
    if value < today():
        raise ValueError("Start date cannot be in the past")
    if value > today() + timedelta(days=MAX_DAYS_AHEAD):
        raise ValueError("Start date must be within the next two years")
    return value


def check_unique(values: list[str]) -> list[str]:
    if len(set(values)) != len(values):
        raise ValueError("Interests must not be repeated")
    return values
