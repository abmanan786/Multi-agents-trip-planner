"""Rule-based version of every agent.

Mock mode always uses these functions. Live mode uses them when the AI service
fails or keeps giving invalid answers. They return the same Pydantic models as
the AI agents, so the rest of the system does not care who produced an answer.
"""

from collections import Counter
from decimal import Decimal
from math import asin, cos, radians, sin, sqrt

from app.context import PlanContext, PlanDraft
from app.schemas import (
    BudgetBreakdown, BudgetReview, CheaperOption, DaySelection, FinalSummary, ItineraryChoice,
    Place, Route, TransportHotelChoice, TripBrief, WeatherAdvice,
)
from app.utils.itinerary import SLOTS, Itinerary, SlotKey, activity_times, fitting_slots

STYLE_TO_TIER = {"budget": "budget", "balanced": "standard", "comfort": "luxury"}
NEARBY_KM = 35


def pkr(amount: Decimal) -> str:
    """80000 -> 'PKR 80,000' (paisa shown only when present)."""
    return f"PKR {amount:,.0f}" if amount == amount.to_integral_value() else f"PKR {amount:,.2f}"


def trip_brief(ctx: PlanContext) -> TripBrief:
    r = ctx.request
    interests = " and ".join(r.interests)
    return TripBrief(
        trip_focus=f"A {r.days}-day {r.style} trip to {ctx.destination.name} for {r.travelers} "
                   f"traveller(s) focused on {interests}.",
        transport_hotel_instructions=f"Choose a {STYLE_TO_TIER[r.style]} tier hotel and transport that suits a "
                                     f"{r.style} style.",
        activities_instructions=f"Prefer {interests} places and keep nearby places on the same day.",
        weather_instructions="Summarise the estimated weather and prepare a packing list.",
        budget_instructions=f"Keep the total within {pkr(r.budget)}.",
    )


def choose_route(routes: list[Route], style: str) -> Route:
    """budget: cheapest, comfort: fastest, balanced: best mix of price and time."""
    if style == "budget":
        return min(routes, key=lambda x: (x.price_per_person, x.estimated_hours))
    if style == "comfort":
        return min(routes, key=lambda x: (x.estimated_hours, x.price_per_person))
    max_price = max(x.price_per_person for x in routes)
    max_hours = max(x.estimated_hours for x in routes)
    return min(routes, key=lambda x: (float(x.price_per_person / max_price) + x.estimated_hours / max_hours,
                                      x.price_per_person))


def transport_hotel(ctx: PlanContext) -> TransportHotelChoice:
    style = ctx.request.style
    route = choose_route(ctx.routes, style)
    tier = STYLE_TO_TIER[style]
    hotel = max((h for h in ctx.hotels if h.tier == tier), key=lambda h: h.rating)
    return TransportHotelChoice(
        route_id=route.id, hotel_id=hotel.id,
        reason=f"{route.mode.title()} and a {tier} hotel match the {style} travel style.")


def distance_km(a: Place, b: Place) -> float:
    """Straight-line distance (haversine formula)."""
    lat1, lon1, lat2, lon2 = map(radians, (a.latitude, a.longitude, b.latitude, b.longitude))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def build_itinerary(ctx: PlanContext, slots: list[SlotKey]) -> Itinerary:
    """Fill the slots: first one activity per day, then the remaining slots.

    Interests come first. Paid places outside the interests are used only when a
    day would otherwise be empty; remaining slots stay as free time.
    """
    interests = set(ctx.request.interests)
    itinerary: Itinerary = {}
    categories: Counter[str] = Counter()

    def best_place(key: SlotKey, allow_paid_extra: bool) -> Place | None:
        same_day = [ctx.places[p] for (d, _), p in itinerary.items() if d == key[0]]
        options = []
        for place in ctx.places.values():
            if place.id in itinerary.values() or not activity_times(place, key[1]):
                continue
            group = 0 if place.category in interests else 1 if place.entry_fee == 0 else 2
            if group == 2 and not allow_paid_extra:
                continue
            if any(distance_km(place, other) > NEARBY_KM for other in same_day):
                continue  # too far from the other places of this day
            # Places that can be visited in the evening are saved for the evening.
            save_for_evening = key[1] != "evening" and "evening" in fitting_slots(place)
            fee = place.entry_fee if ctx.request.style == "budget" else 0
            options.append(((group, save_for_evening, categories[place.category], fee, place.id), place))
        return min(options, key=lambda o: o[0])[1] if options else None

    def fill(key: SlotKey, allow_paid_extra: bool) -> bool:
        if key not in itinerary and (place := best_place(key, allow_paid_extra)):
            itinerary[key] = place.id
            categories[place.category] += 1
            return True
        return False

    # Days with few slots choose first; full days have more alternatives.
    slots_per_day = Counter(d for d, _ in slots)
    for day in sorted(slots_per_day, key=lambda d: (slots_per_day[d], d)):
        # any() stops at the first slot of the day that could be filled
        any(fill(key, True) for key in slots if key[0] == day)
    for name in SLOTS:
        for key in slots:
            if key[1] == name:
                fill(key, False)
    return itinerary


def fill_empty_days(ctx: PlanContext, itinerary: Itinerary, slots: list[SlotKey]) -> None:
    """Repair days that lost their activities, without changing the cost.

    First an unused free place is tried, then a place is moved from a day with several.
    """
    for day in sorted({d for d, _ in slots} - {d for d, _ in itinerary}):
        per_day = Counter(d for d, _ in itinerary)
        unused = [(None, p) for p in ctx.places.values() if p.entry_fee == 0 and p.id not in itinerary.values()]
        unused.sort(key=lambda o: (o[1].category not in ctx.request.interests, o[1].id))
        movable = [(k, ctx.places[p]) for k, p in itinerary.items() if per_day[k[0]] > 1]
        for old_key, place in unused + movable:
            new_key = next((k for k in slots if k[0] == day and activity_times(place, k[1])), None)
            if new_key:
                itinerary.pop(old_key, None)
                itinerary[new_key] = place.id
                break


def itinerary_choice(ctx: PlanContext, slots: list[SlotKey]) -> ItineraryChoice:
    itinerary = build_itinerary(ctx, slots)
    days = [DaySelection(day=d, **{s: itinerary.get((d, s)) for s in SLOTS})
            for d in sorted({day for day, _ in slots})]
    return ItineraryChoice(days=days, reason="Places were matched to the interests, opening hours and travel times.")


def weather_advice(ctx: PlanContext) -> WeatherAdvice:
    daily = ctx.weather.daily
    low, high = min(d.min_temp_c for d in daily), max(d.max_temp_c for d in daily)
    rain = max(d.rain_chance_percent for d in daily)
    packing = ["CNIC or passport", "Personal medicines and first-aid kit", "Phone charger and power bank",
               "Comfortable walking shoes"]
    tips = [ctx.weather.season_note]
    if low <= 5:
        packing += ["Warm jacket", "Thermal layers", "Gloves, cap and warm socks"]
        tips.append("Mornings and nights can be very cold, so dress in layers.")
    elif low <= 15:
        packing.append("Light jacket or sweater")
    if high >= 30:
        packing += ["Light cotton clothes", "Sunscreen and sun hat", "Refillable water bottle"]
        tips.append("Avoid outdoor sightseeing in the hottest hours and drink enough water.")
    else:
        packing.append("Sunglasses")
    if rain >= 25:
        packing.append("Umbrella or raincoat")
        tips.append("Keep some extra time in the plan because rain can delay road travel.")
    if "adventure" in ctx.request.interests:
        packing.append("Small backpack and quick-dry clothes")
    return WeatherAdvice(
        summary=f"Estimated temperature in {ctx.destination.name} is {low:g} to {high:g} °C with up to a "
                f"{rain}% chance of rain or snow on a day. {ctx.weather.note}",
        packing_list=packing, travel_tips=tips)


def budget_review(ctx: PlanContext, breakdown: BudgetBreakdown, minimum: Decimal) -> BudgetReview:
    if breakdown.within_budget:
        return BudgetReview(
            verdict="within_budget",
            explanation=f"The estimated total of {pkr(breakdown.total_cost)} fits the budget of "
                        f"{pkr(breakdown.budget)} and leaves {pkr(breakdown.budget - breakdown.total_cost)}.")
    explanation = (f"The estimated total of {pkr(breakdown.total_cost)} is {pkr(breakdown.shortfall)} above the "
                   f"budget of {pkr(breakdown.budget)}. ")
    if minimum > breakdown.budget:
        explanation += (f"Even the cheapest sample hotel, transport and food with free activities need about "
                        f"{pkr(minimum)}.")
    else:
        explanation += "Cheaper alternatives are needed."
    parts = {"hotel": breakdown.hotel_cost, "transport": breakdown.transport_cost,
             "activities": breakdown.activities_cost, "food": breakdown.food_cost}
    biggest = max(parts, key=parts.get)
    return BudgetReview(verdict="over_budget", explanation=explanation,
                        revision_requests=[f"Reduce the {biggest} cost first; it is the largest part."])


def cheaper_option(option_ids: list[str]) -> CheaperOption:
    """Candidates are ordered with the smallest step down first."""
    return CheaperOption(option_id=option_ids[0], reason="The next cheaper option was selected.")


def best_free_place(ctx: PlanContext, itinerary: Itinerary, key: SlotKey) -> Place | None:
    """Unused free place for a slot, matching the interests if possible."""
    old = ctx.places[itinerary[key]]
    options = [p for p in ctx.places.values()
               if p.entry_fee == 0 and p.id not in itinerary.values() and activity_times(p, key[1])]
    return min(options, default=None,
               key=lambda p: (p.category not in ctx.request.interests, p.category != old.category, p.id))


def final_summary(ctx: PlanContext, draft: PlanDraft, breakdown: BudgetBreakdown) -> FinalSummary:
    r, name = ctx.request, ctx.destination.name
    names = [ctx.places[p].name for p in draft.itinerary.values()][:3]
    highlights = f" Highlights include {', '.join(names)}." if names else ""
    status = ("fits your budget" if breakdown.within_budget
              else f"is {pkr(breakdown.shortfall)} above your budget")
    tips = ["Confirm prices, timings and road conditions before you travel; this plan uses sample data.",
            "Carry some cash because card payment is not available everywhere."]
    if draft.route.estimated_hours >= 10:
        tips.append("The journey is long, so plan rest stops and avoid a tight schedule after arrival.")
    return FinalSummary(
        title=f"{r.days}-Day {name} {r.interests[0].title()} Trip from {r.from_.title()}",
        summary=f"Travel from {r.from_.title()} to {name} by {draft.route.mode} and stay at {draft.hotel.name}."
                f"{highlights} The estimated total is {pkr(breakdown.total_cost)}, which {status}.",
        travel_tips=tips)
