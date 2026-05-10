"""Price utilities."""

from __future__ import annotations


def to_points(price_diff: float, symbol: str = "XAUUSD") -> float:
    if symbol.upper().startswith("XAU"):
        return price_diff / 0.01
    return price_diff / 0.0001
