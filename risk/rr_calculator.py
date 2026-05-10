"""RR calculator."""

from __future__ import annotations


def calculate_rr(entry: float, sl: float, tp: float) -> float:
    risk = abs(entry - sl)
    reward = abs(tp - entry)
    return (reward / risk) if risk > 0 else 0.0
