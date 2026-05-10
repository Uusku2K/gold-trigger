"""PDH/PDL raid helper."""

from __future__ import annotations


def raid_side(pdh_sweep: bool, pdl_sweep: bool) -> str:
    if pdh_sweep:
        return "SELL"
    if pdl_sweep:
        return "BUY"
    return "NONE"
