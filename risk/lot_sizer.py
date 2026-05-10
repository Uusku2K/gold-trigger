"""Lot sizing helper."""

from __future__ import annotations


def lot_for_risk(balance: float, risk_pct: float, entry: float, sl: float) -> float:
    risk_amt = balance * (risk_pct / 100.0)
    dist = abs(entry - sl)
    if dist <= 0:
        return 0.01
    lot = risk_amt / (dist * 100)
    return round(max(0.01, min(lot, 1.0)), 2)
