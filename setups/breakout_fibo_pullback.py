from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class BreakoutFiboPullbackSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="BREAKOUT_FIBO_PULLBACK")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.breakout_up and context.bos_up and context.fibo_buy_zone:
            if context.bullish_trigger or context.retest_hold:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 2, tp2=context.price + 10, tp3=context.price + 16, rr=2.4, reasons=["Breakout up","Fibo pullback","Bullish trigger"], setup_tags=["breakout","fibo"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 2, tp2=context.price + 10, tp3=context.price + 16, rr=1.8, reasons=["Breakout up","Fibo pullback","Waiting trigger"], setup_tags=["breakout","fibo"], lifecycle_state="ENTRY_READY")

        if context.breakout_down and context.bos_down and context.fibo_sell_zone:
            if context.bearish_trigger or context.retest_hold:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 2, tp2=context.price - 10, tp3=context.price - 16, rr=2.4, reasons=["Breakout down","Fibo pullback","Bearish trigger"], setup_tags=["breakout","fibo"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 2, tp2=context.price - 10, tp3=context.price - 16, rr=1.8, reasons=["Breakout down","Fibo pullback","Waiting trigger"], setup_tags=["breakout","fibo"], lifecycle_state="ENTRY_READY")

        if context.breakout_up or context.breakout_down:
            direction = "BUY" if context.breakout_up else "SELL"
            return SignalCandidate(source=self.source, direction=direction, entry=context.price, sl=context.range_midline, tp1=context.range_high if direction == "BUY" else context.range_low, tp2=context.price, tp3=context.price, rr=1.6, reasons=["Breakout detected","Pullback forming"], setup_tags=["breakout","fibo"], lifecycle_state="PREPARE")
        return None
