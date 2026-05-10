"""Premium discount state."""

from __future__ import annotations


def premium_discount_state(price: float, range_high: float, range_low: float) -> str:
    mid = (range_high + range_low) / 2.0
    if price > mid:
        return "PREMIUM"
    if price < mid:
        return "DISCOUNT"
    return "NEUTRAL"
