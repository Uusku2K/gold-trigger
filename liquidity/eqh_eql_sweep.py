"""EQH/EQL sweep helper."""

from __future__ import annotations


def eq_sweep_side(eqh_sweep: bool, eql_sweep: bool) -> str:
    if eqh_sweep:
        return "SELL"
    if eql_sweep:
        return "BUY"
    return "NONE"
