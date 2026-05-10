from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class TrendReloadSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="TREND_RELOAD")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.htf_bias == "SELL" and context.fibo_sell_zone and context.market_state in {"TREND_DOWN", "BREAKOUT_DOWN"}:
            if context.bearish_trigger or context.retest_hold:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high, tp1=context.range_low, tp2=context.previous_day_low, tp3=context.weekly_low, rr=2.6, reasons=["HTF down bias","Reload in fibo sell zone","Continuation trigger"], setup_tags=["trend","reload"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high, tp1=context.range_low, tp2=context.previous_day_low, tp3=context.weekly_low, rr=1.8, reasons=["HTF down bias","Reload in fibo sell zone","Waiting trigger"], setup_tags=["trend","reload"], lifecycle_state="ENTRY_READY")

        if context.htf_bias == "BUY" and context.fibo_buy_zone and context.market_state in {"TREND_UP", "BREAKOUT_UP"}:
            if context.bullish_trigger or context.retest_hold:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low, tp1=context.range_high, tp2=context.previous_day_high, tp3=context.weekly_high, rr=2.6, reasons=["HTF up bias","Reload in fibo buy zone","Continuation trigger"], setup_tags=["trend","reload"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low, tp1=context.range_high, tp2=context.previous_day_high, tp3=context.weekly_high, rr=1.8, reasons=["HTF up bias","Reload in fibo buy zone","Waiting trigger"], setup_tags=["trend","reload"], lifecycle_state="ENTRY_READY")
        return None
