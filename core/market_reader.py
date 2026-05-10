"""Market state reader based on context flags."""

from __future__ import annotations

from core.context import MarketContext


class MarketReader:
    def detect_state(self, ctx: MarketContext) -> str:
        if ctx.spike_up:
            return "SPIKE_UP"
        if ctx.spike_down:
            return "SPIKE_DOWN"
        if ctx.breakout_up:
            return "BREAKOUT_UP"
        if ctx.breakout_down:
            return "BREAKOUT_DOWN"
        if (ctx.bos_up and ctx.choch_up) or (ctx.htf_bias == "BUY" and ctx.bos_up):
            return "TREND_UP"
        if (ctx.bos_down and ctx.choch_down) or (ctx.htf_bias == "SELL" and ctx.bos_down):
            return "TREND_DOWN"
        if ctx.volatility_state == "LOW_VOL":
            return "LOW_VOL"
        return "RANGE"
