"""Time rules of an itinerary: which slots are free and which place fits where.

An itinerary is a plain dict: {(day_number, slot_name): place_id}.
Times are "hours since midnight of day 1", so 33.5 means day 2 at 09:30.
"""

from app.exceptions import AgentOutputError
from app.schemas import ItineraryChoice, Place, Route

SLOTS: dict[str, tuple[float, float]] = {
    "morning": (9.0, 12.5),
    "afternoon": (13.5, 17.0),
    "evening": (17.5, 20.5),
}
DEPARTURE_HOUR = 8.0       # outbound journey starts at 08:00 on day 1
RETURN_ARRIVAL_HOUR = 22.0  # travellers are home by 22:00 on the last day
TRANSFER_HOURS = 0.5       # time between the station/airport and the first/last activity

SlotKey = tuple[int, str]
Itinerary = dict[SlotKey, str]


def to_hours(text: str) -> float:
    hours, minutes = text.split(":")
    return int(hours) + int(minutes) / 60


def to_clock(hours: float) -> str:
    minutes = round(hours * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def travel_window(route: Route, days: int) -> tuple[float, float]:
    """(arrival at destination, departure from destination) in hours since day 1."""
    arrival = DEPARTURE_HOUR + route.estimated_hours
    departure = (days - 1) * 24 + RETURN_ARRIVAL_HOUR - route.estimated_hours
    return arrival, departure


def available_slots(route: Route, days: int) -> list[SlotKey]:
    """Slots in which the travellers are really at the destination."""
    arrival, departure = travel_window(route, days)
    result = []
    for day in range(1, days + 1):
        midnight = (day - 1) * 24
        for name, (start, end) in SLOTS.items():
            if midnight + start >= arrival + TRANSFER_HOURS and midnight + end <= departure - TRANSFER_HOURS:
                result.append((day, name))
    return result


def feasible_routes(routes: list[Route], days: int) -> list[Route]:
    """Routes that leave time for at least one activity."""
    return [r for r in routes if available_slots(r, days)]


def activity_times(place: Place, slot: str) -> tuple[float, float] | None:
    """Start/end of a visit inside the slot and opening hours, or None if it cannot fit."""
    slot_start, slot_end = SLOTS[slot]
    start = max(slot_start, to_hours(place.opening_hours.open))
    end = start + place.duration_hours
    if end > min(slot_end, to_hours(place.opening_hours.close)):
        return None
    return start, end


def fitting_slots(place: Place) -> list[str]:
    return [s for s in SLOTS if activity_times(place, s)]


def itinerary_problems(itinerary: Itinerary, places: dict[str, Place], destination_id: str,
                       slots: list[SlotKey]) -> list[str]:
    """Every rule the itinerary breaks. An empty list means it is valid."""
    problems, seen = [], set()
    for (day, slot), place_id in itinerary.items():
        place = places.get(place_id)
        if place is None or place.destination_id != destination_id:
            problems.append(f"day {day} {slot}: '{place_id}' is not a place of this destination")
            continue
        if place_id in seen:
            problems.append(f"day {day} {slot}: '{place_id}' is used more than once")
        seen.add(place_id)
        if (day, slot) not in slots:
            problems.append(f"day {day} {slot}: travellers are not at the destination in this slot")
        elif not activity_times(place, slot):
            problems.append(f"day {day} {slot}: '{place_id}' only fits {fitting_slots(place)}")
    return problems


def choice_to_itinerary(choice: ItineraryChoice, places: dict[str, Place], destination_id: str,
                        slots: list[SlotKey], every_day: bool = True) -> Itinerary:
    """Convert the Activities Agent's answer and reject it if any rule is broken.

    every_day=False accepts empty days. It is used for the rules, which already fill
    as many days as the dataset allows and must never fail.
    """
    itinerary: Itinerary = {}
    problems = []
    for day in choice.days:
        for slot in SLOTS:
            place_id = getattr(day, slot)
            if place_id:
                if (day.day, slot) in itinerary:
                    problems.append(f"day {day.day} is listed twice")
                itinerary[(day.day, slot)] = place_id
    problems += itinerary_problems(itinerary, places, destination_id, slots)
    for day in sorted({d for d, slot in slots if slot != "evening"}):
        if every_day and not any(key[0] == day for key in itinerary):
            problems.append(f"day {day} has no activity")
    if every_day and not itinerary:
        problems.append("the itinerary is empty")
    if problems:
        raise AgentOutputError("; ".join(problems[:6]))
    return itinerary


def refit(itinerary: Itinerary, places: dict[str, Place], slots: list[SlotKey]) -> Itinerary:
    """Adapt an itinerary to new travel times (used when transport changes).

    Visits that still fit stay in place; the others move to a free slot if possible.
    """
    kept = {key: pid for key, pid in itinerary.items() if key in slots}
    for key, place_id in itinerary.items():
        if key in kept:
            continue
        for free in slots:
            if free not in kept and activity_times(places[place_id], free[1]):
                kept[free] = place_id
                break
    return kept
