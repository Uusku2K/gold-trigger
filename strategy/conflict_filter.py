"""Conflict filtering for BUY vs SELL candidates."""

from __future__ import annotations

from dataclasses import dataclass

from strategy.models import SignalCandidate


@dataclass
class ConflictResult:
    candidates: list[SignalCandidate]
    conflict: bool
    reason: str


def resolve_conflicts(candidates: list[SignalCandidate]) -> ConflictResult:
    buys = [c for c in candidates if c.direction == "BUY"]
    sells = [c for c in candidates if c.direction == "SELL"]

    if buys and not sells:
        return ConflictResult(candidates=buys, conflict=False, reason="BUY side only")
    if sells and not buys:
        return ConflictResult(candidates=sells, conflict=False, reason="SELL side only")
    if not buys and not sells:
        return ConflictResult(candidates=[], conflict=False, reason="No candidates")

    best_buy = sorted(buys, key=lambda x: (x.score, x.rr), reverse=True)[0]
    best_sell = sorted(sells, key=lambda x: (x.score, x.rr), reverse=True)[0]

    if abs(best_buy.score - best_sell.score) <= 2:
        return ConflictResult(candidates=[], conflict=True, reason="Score conflict <= 2")

    if (best_buy.score, best_buy.rr) > (best_sell.score, best_sell.rr):
        return ConflictResult(candidates=[best_buy], conflict=True, reason="BUY side won conflict")
    return ConflictResult(candidates=[best_sell], conflict=True, reason="SELL side won conflict")
