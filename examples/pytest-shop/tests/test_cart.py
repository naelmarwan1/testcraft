from decimal import Decimal

import pytest


def test_empty_cart_totals_zero(cart):
    assert cart.total() == Decimal("0.00")


def test_total_sums_line_subtotals(stocked_cart):
    assert stocked_cart.total() == Decimal("7.00")


def test_adding_same_sku_merges_quantity(cart):
    cart.add_item("pen", "1.50", 2)
    cart.add_item("pen", "1.50", 3)
    assert cart.items["pen"].quantity == 5


def test_bulk_discount_applies_to_large_line(cart):
    cart.add_item("pen", "1.00", 12)
    assert cart.total() == Decimal("10.80")


def test_rejects_zero_quantity(cart):
    with pytest.raises(ValueError):
        cart.add_item("pen", "1.00", 0)
