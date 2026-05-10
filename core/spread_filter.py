"""Spread checks."""

from __future__ import annotations


def spread_ok(spread_points: float, max_points: float = 35.0) -> bool:
    return spread_points <= max_points
