from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class RangeMidlineReclaimSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="RANGE_MIDLINE_RECLAIM")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.sweep_low and context.price > context.range_midline:
            if context.bullish_trigger or context.choch_up:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low - 0.8, tp1=context.range_high, tp2=context.previous_day_high, tp3=context.weekly_high, rr=2.1, reasons=["Range low sweep","Midline reclaim","Bullish confirmation"], setup_tags=["range","midline"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low - 0.8, tp1=context.range_high, tp2=context.previous_day_high, tp3=context.weekly_high, rr=1.7, reasons=["Range low sweep","Midline reclaim","Waiting trigger"], setup_tags=["range","midline"], lifecycle_state="ENTRY_READY")

        if context.sweep_high and context.price < context.range_midline:
            if context.bearish_trigger or context.choch_down:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high + 0.8, tp1=context.range_low, tp2=context.previous_day_low, tp3=context.weekly_low, rr=2.1, reasons=["Range high sweep","Midline rejection","Bearish confirmation"], setup_tags=["range","midline"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high + 0.8, tp1=context.range_low, tp2=context.previous_day_low, tp3=context.weekly_low, rr=1.7, reasons=["Range high sweep","Midline rejection","Waiting trigger"], setup_tags=["range","midline"], lifecycle_state="ENTRY_READY")

        return None
