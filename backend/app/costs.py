"""All money calculations. The AI never calculates a price; only this file does.

Decimal is used instead of float so that amounts are exact.
"""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

from app.schemas import BudgetBreakdown

BUFFER_RATE = Decimal("0.05")
PAISA = Decimal("0.01")
# Rough starting shares of the budget (proposal, step 2). They guide the agents only.
BUDGET_SHARES = {
    "transport": Decimal("0.30"),
    "hotel": Decimal("0.30"),
    "food": Decimal("0.20"),
    "activities": Decimal("0.08"),
    "local_transport": Decimal("0.07"),
    "buffer": Decimal("0.05"),
}


def round_money(amount: Decimal) -> Decimal:
    return amount.quantize(PAISA, rounding=ROUND_HALF_UP)


def nights_for(days: int) -> int:
    return days - 1


def rooms_for(travelers: int) -> int:
    """Two travellers share a room; an odd traveller gets an extra room."""
    return (travelers + 1) // 2


def hotel_cost(days: int, travelers: int, price_per_night: Decimal) -> Decimal:
    return nights_for(days) * rooms_for(travelers) * price_per_night


def transport_cost(outbound_fare: Decimal, return_fare: Decimal, travelers: int) -> Decimal:
    """Fares are per person, so both directions are multiplied by the travellers."""
    return (outbound_fare + return_fare) * travelers


def food_cost(days: int, travelers: int, daily_rate: Decimal) -> Decimal:
    return days * travelers * daily_rate


def local_transport_cost(days: int, daily_rate: Decimal) -> Decimal:
    return days * daily_rate


def activities_cost(entry_fees: Iterable[Decimal], travelers: int) -> Decimal:
    return sum(entry_fees, Decimal(0)) * travelers


def buffer_cost(subtotal: Decimal) -> Decimal:
    return round_money(subtotal * BUFFER_RATE)


def budget_shares(budget: Decimal) -> dict[str, Decimal]:
    return {name: round_money(budget * share) for name, share in BUDGET_SHARES.items()}


def calculate_budget(*, days: int, travelers: int, budget: Decimal, price_per_night: Decimal,
                     fare: Decimal, food_rate: Decimal, local_rate: Decimal,
                     entry_fees: Iterable[Decimal]) -> BudgetBreakdown:
    """Full breakdown of a trip. The return journey costs the same as the outbound one."""
    hotel = hotel_cost(days, travelers, price_per_night)
    transport = transport_cost(fare, fare, travelers)
    food = food_cost(days, travelers, food_rate)
    local = local_transport_cost(days, local_rate)
    activities = activities_cost(entry_fees, travelers)
    subtotal = hotel + transport + food + local + activities
    buffer = buffer_cost(subtotal)
    total = subtotal + buffer
    return BudgetBreakdown(
        hotel_cost=hotel, transport_cost=transport, food_cost=food,
        local_transport_cost=local, activities_cost=activities, buffer_cost=buffer,
        total_cost=total, cost_per_person=round_money(total / travelers), budget=budget,
        within_budget=total <= budget, shortfall=max(total - budget, Decimal(0)),
    )
