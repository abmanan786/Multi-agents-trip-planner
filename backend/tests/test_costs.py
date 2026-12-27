"""Formulas of costs.py. Expected values were worked out by hand."""

from decimal import Decimal as D

import pytest

from app import costs


@pytest.mark.parametrize("travelers, rooms", [(1, 1), (2, 1), (3, 2), (4, 2), (5, 3), (10, 5)])
def test_rooms_are_rounded_up(travelers, rooms):
    assert costs.rooms_for(travelers) == rooms


def test_single_formulas():
    assert costs.nights_for(5) == 4
    assert costs.hotel_cost(5, 3, D(8000)) == 64000          # 4 nights x 2 rooms x 8000
    assert costs.transport_cost(D(5500), D(6000), 2) == 23000  # (5500 + 6000) x 2
    assert costs.food_cost(5, 2, D(1700)) == 17000
    assert costs.local_transport_cost(5, D(3000)) == 15000
    assert costs.activities_cost([D(1500), D(0), D(200)], 2) == 3400
    assert costs.activities_cost([], 4) == 0
    assert costs.buffer_cost(D(90000)) == 4500


def breakdown(budget):
    return costs.calculate_budget(
        days=5, travelers=2, budget=D(budget), price_per_night=D(8000), fare=D(5500),
        food_rate=D(1700), local_rate=D(3000), entry_fees=[D(1500), D(200)])


def test_full_breakdown():
    b = breakdown(100000)
    assert (b.hotel_cost, b.transport_cost, b.food_cost) == (32000, 22000, 17000)
    assert (b.local_transport_cost, b.activities_cost) == (15000, 3400)
    assert b.buffer_cost == 4470           # 5% of 89,400
    assert b.total_cost == 93870
    assert b.cost_per_person == 46935
    assert b.within_budget and b.shortfall == 0


def test_budget_limits_are_exact():
    assert breakdown(93870).within_budget                    # exactly equal still fits
    over = breakdown(93869)
    assert not over.within_budget and over.shortfall == 1


def test_decimal_values_have_no_float_error():
    b = costs.calculate_budget(days=2, travelers=3, budget=D(1), price_per_night=D("0.10"), fare=D("0.20"),
                               food_rate=D("0.10"), local_rate=D("0.10"), entry_fees=[])
    assert b.total_cost == D("2.31")      # 0.20 + 1.20 + 0.60 + 0.20 + 0.11
    assert b.cost_per_person == D("0.77")


def test_budget_shares_use_the_whole_budget():
    assert sum(costs.BUDGET_SHARES.values()) == 1
    assert sum(costs.budget_shares(D(80000)).values()) == 80000
