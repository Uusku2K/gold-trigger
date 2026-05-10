"""Source routing based on market state."""

from __future__ import annotations

from core.context import MarketContext


def route_sources(context: MarketContext) -> list[str]:
    active: set[str] = set()

    if context.market_state == "RANGE":
        active.update([
            "RANGE_TO_BIG_BUY",
            "RANGE_TO_BIG_SELL",
            "ASIA_SWEEP_REVERSAL",
            "LONDON_NY_FAKEOUT",
            "RANGE_MIDLINE_RECLAIM",
            "EQH_EQL_SWEEP",
        ])

    if context.market_state in {"SPIKE_UP", "SPIKE_DOWN"}:
        active.update([
            "SPIKE_FAKEOUT_REVERSAL",
            "SPIKE_CONTINUATION",
            "STOP_HUNT_V_REVERSAL",
            "NEWS_SPIKE_FADE",
        ])

    if context.market_state in {"BREAKOUT_UP", "BREAKOUT_DOWN"}:
        active.update([
            "BREAKOUT_FIBO_PULLBACK",
            "BREAKOUT_RETEST_FIBO",
            "SESSION_OPEN_EXPANSION",
            "LIQUIDITY_GRAB_EXPANSION",
        ])

    if context.market_state in {"TREND_UP", "TREND_DOWN"}:
        active.update([
            "TREND_RELOAD",
            "LONDON_NY_CONTINUATION",
            "PREMIUM_DISCOUNT_ENTRY",
            "HTF_LIQUIDITY_TARGET",
        ])

    active.update(["PDH_PDL_RAID", "EQH_EQL_SWEEP", "HTF_LIQUIDITY_TARGET"])

    if context.asia_high_sweep or context.asia_low_sweep:
        active.add("ASIA_SWEEP_REVERSAL")

    return sorted(active)
