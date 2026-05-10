"""Sweep classifier."""

from __future__ import annotations


def classify_sweep(sweep_high: bool, sweep_low: bool) -> str:
    if sweep_high:
        return "HIGH_SWEEP"
    if sweep_low:
        return "LOW_SWEEP"
    return "NONE"
