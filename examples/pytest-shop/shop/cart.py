"""Shopping cart with a per-line bulk discount (see docs/pricing.md)."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

BULK_THRESHOLD = 10
BULK_DISCOUNT = Decimal("0.10")
CENTS = Decimal("0.01")


@dataclass
class LineItem:
    sku: str
    unit_price: Decimal
    quantity: int

    def subtotal(self) -> Decimal:
        price = self.unit_price * self.quantity
        if self.quantity > BULK_THRESHOLD:
            price -= price * BULK_DISCOUNT
        return price.quantize(CENTS, rounding=ROUND_HALF_UP)


@dataclass
class Cart:
    items: dict[str, LineItem] = field(default_factory=dict)

    def add_item(self, sku: str, unit_price: str, quantity: int = 1) -> None:
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        price = Decimal(unit_price)
        if price < 0:
            raise ValueError("unit price cannot be negative")
        if sku in self.items:
            self.items[sku].quantity += quantity
        else:
            self.items[sku] = LineItem(sku, price, quantity)

    def remove_item(self, sku: str, quantity: int | None = None) -> None:
        if sku not in self.items:
            raise KeyError(sku)
        line = self.items[sku]
        if quantity is not None and quantity < 1:
            raise ValueError("quantity must be at least 1")
        if quantity is None or quantity >= line.quantity:
            del self.items[sku]
        else:
            line.quantity -= quantity

    def total(self) -> Decimal:
        return sum((line.subtotal() for line in self.items.values()), Decimal("0.00"))

    def is_empty(self) -> bool:
        return not self.items
