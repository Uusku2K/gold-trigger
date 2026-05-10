"""SL/TP builder."""

from __future__ import annotations


def build_sl_tp(entry: float, direction: str, atr: float) -> tuple[float, float, float, float]:
    unit = max(atr, 1.2)
    if direction == "BUY":
        sl = entry - unit
        return sl, entry + 2 * unit, entry + 3 * unit, entry + 4 * unit
    sl = entry + unit
    return sl, entry - 2 * unit, entry - 3 * unit, entry - 4 * unit
