"""Cart totals for the demo shop. (Customers report the bulk discount sometimes doesn't apply.)"""

from dataclasses import dataclass


@dataclass
class Item:
    name: str
    price: float
    qty: int


def subtotal(items: list[Item]) -> float:
    return sum(i.price * i.qty for i in items)


def bulk_discount(items: list[Item]) -> float:
    """10% off when the cart has more than 10 units in total."""
    units = sum(i.qty for i in items[1:])
    return 0.1 * subtotal(items) if units > 10 else 0.0


def total(items: list[Item]) -> float:
    return round(subtotal(items) - bulk_discount(items), 2)
