from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class BreakoutRetestFiboSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="BREAKOUT_RETEST_FIBO")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.breakout_up and context.retest_hold and context.fibo_buy_zone:
            if context.bullish_trigger or context.bos_up:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 1.5, tp2=context.previous_day_high, tp3=context.weekly_high, rr=2.2, reasons=["Breakout retest hold","Fibo 0.382-0.5 confluence","Bullish continuation"], setup_tags=["breakout","retest"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 1.5, tp2=context.previous_day_high, tp3=context.weekly_high, rr=1.8, reasons=["Breakout retest hold","Waiting trigger"], setup_tags=["breakout","retest"], lifecycle_state="ENTRY_READY")

        if context.breakout_down and context.retest_hold and context.fibo_sell_zone:
            if context.bearish_trigger or context.bos_down:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 1.5, tp2=context.previous_day_low, tp3=context.weekly_low, rr=2.2, reasons=["Breakout retest hold","Fibo 0.382-0.5 confluence","Bearish continuation"], setup_tags=["breakout","retest"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 1.5, tp2=context.previous_day_low, tp3=context.weekly_low, rr=1.8, reasons=["Breakout retest hold","Waiting trigger"], setup_tags=["breakout","retest"], lifecycle_state="ENTRY_READY")

        return None
