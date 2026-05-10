"""Fibo validator."""

from __future__ import annotations


def fibo_ready(swing_high: float, swing_low: float) -> bool:
    return swing_high > swing_low > 0
