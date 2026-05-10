"""Fibonacci zone checker."""

from __future__ import annotations


def in_zone(price: float, low: float, high: float) -> bool:
    return low <= price <= high
