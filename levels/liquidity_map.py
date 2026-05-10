"""Liquidity map helper."""

from __future__ import annotations


def nearest_liquidity_targets(direction: str, levels: list[float], entry: float) -> list[float]:
    if direction == "BUY":
        return sorted([x for x in levels if x > entry])
    return sorted([x for x in levels if x < entry], reverse=True)
