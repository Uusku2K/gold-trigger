"""Risk manager is the only trade permission gate."""

from __future__ import annotations

from core.context import MarketContext
from strategy.models import SignalCandidate
from config.risk import RR_REJECT_BELOW, RR_A_MIN, PREFERRED_A_PLUS_RR, MAX_SL_ATR_MULTIPLIER, MAX_DAILY_TRADES, MAX_OPEN_TRADES


class RiskManager:
    def __init__(self) -> None:
        self.trades_today = 0
        self.open_trades = 0
        self._day_key = ""

    def on_bar(self, day_key: str) -> None:
        if self._day_key != day_key:
            self._day_key = day_key
            self.trades_today = 0

    def register_trade(self) -> None:
        self.trades_today += 1

    def approve(self, c: SignalCandidate, ctx: MarketContext) -> tuple[bool, str]:
        if c.rr < RR_REJECT_BELOW:
            return False, "RR below 1.5"

        if c.grade in {"A", "A+"} and c.rr < RR_A_MIN:
            return False, "A/A+ requires RR >= 2.0"

        if c.grade == "A+" and c.rr < PREFERRED_A_PLUS_RR:
            return False, "A+ requires RR >= 3"
        if not ctx.spread_ok:
            return False, "Spread not acceptable"
        if not ctx.volatility_ok:
            return False, "Volatility not acceptable"
        if ctx.market_state == "LOW_VOL":
            return False, "Low volatility regime"
        if not ctx.target_clear:
            return False, "Target not clear"
        if ctx.news_risk and c.grade != "B":
            return False, "News risk active"
        sl_dist = abs(c.entry - c.sl)
        if ctx.atr > 0 and sl_dist > ctx.atr * MAX_SL_ATR_MULTIPLIER:
            return False, "SL too large vs ATR"
        if self.trades_today >= MAX_DAILY_TRADES:
            return False, "Daily guard blocked"
        if self.open_trades >= MAX_OPEN_TRADES:
            return False, "Exposure guard blocked"
        return True, "Risk checks passed"
