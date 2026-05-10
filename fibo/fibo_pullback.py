"""Fibo pullback helper."""

from __future__ import annotations


def valid_pullback(price: float, low: float, high: float) -> bool:
    return low <= price <= high
