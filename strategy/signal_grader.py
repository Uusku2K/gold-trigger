"""Signal scoring and grading."""

from __future__ import annotations

from core.context import MarketContext
from strategy.models import SignalCandidate


def score_candidate(c: SignalCandidate, ctx: MarketContext, aligned_sources: int = 1) -> SignalCandidate:
    score = 0
    rs = " ".join(c.reasons).lower()

    if "sweep" in rs:
        score += 3
    if "bos" in rs or "choch" in rs:
        score += 3
    if "fibo" in rs:
        score += 2
    if "trigger" in rs:
        score += 2
    if c.rr >= 2:
        score += 2
    if c.rr >= 3:
        score += 1
    if "LONDON" in ctx.session or "NEW_YORK" in ctx.session:
        score += 1
    if ctx.htf_bias in {c.direction, "BUY" if c.direction == "BUY" else "SELL"}:
        score += 1
    if (c.direction == "BUY" and ctx.premium_discount_state == "DISCOUNT") or (c.direction == "SELL" and ctx.premium_discount_state == "PREMIUM"):
        score += 1
    if ctx.target_clear:
        score += 2
    if ctx.spread_ok:
        score += 1
    if ctx.volatility_ok:
        score += 1
    score += min(3, max(0, aligned_sources - 1))

    c.score = score
    if score >= 13:
        c.grade = "A+"
        c.tier = "TIER_1"
    elif score >= 10:
        c.grade = "A"
        c.tier = "TIER_2"
    elif score >= 7:
        c.grade = "B"
        c.tier = "TIER_3"
    else:
        c.grade = "C"
        c.tier = "TIER_3"
    c.confidence = min(100, 45 + score * 4)
    return c
