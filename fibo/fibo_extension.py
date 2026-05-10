"""Fibo extension helper."""

from __future__ import annotations


def extension_targets(swing_high: float, swing_low: float, direction: str) -> tuple[float, float]:
    rng = max(0.0, swing_high - swing_low)
    if direction == "BUY":
        return swing_high + 0.272 * rng, swing_high + 0.618 * rng
    return swing_low - 0.272 * rng, swing_low - 0.618 * rng
