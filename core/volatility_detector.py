"""Volatility checks based on ATR."""

from __future__ import annotations


def volatility_state(atr: float) -> str:
    if atr < 0.8:
        return "LOW_VOL"
    if atr > 6.0:
        return "HIGH_VOL"
    return "NORMAL"


def volatility_ok(atr: float) -> bool:
    return 0.8 <= atr <= 6.0
