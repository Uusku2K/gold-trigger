from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class SpikeContinuationSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="SPIKE_CONTINUATION")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.spike_up and context.retest_hold and context.bos_up and context.fibo_buy_zone:
            if context.bullish_trigger:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 2, tp2=context.price + 8, tp3=context.price + 14, rr=2.3, reasons=["Spike continuation up","Retest hold","BOS up","Bullish trigger"], setup_tags=["spike","continuation"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 2, tp2=context.price + 8, tp3=context.price + 14, rr=1.9, reasons=["Spike continuation up","Retest hold","BOS up","Waiting trigger"], setup_tags=["spike","continuation"], lifecycle_state="ENTRY_READY")

        if context.spike_down and context.retest_hold and context.bos_down and context.fibo_sell_zone:
            if context.bearish_trigger:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 2, tp2=context.price - 8, tp3=context.price - 14, rr=2.3, reasons=["Spike continuation down","Retest hold","BOS down","Bearish trigger"], setup_tags=["spike","continuation"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 2, tp2=context.price - 8, tp3=context.price - 14, rr=1.9, reasons=["Spike continuation down","Retest hold","BOS down","Waiting trigger"], setup_tags=["spike","continuation"], lifecycle_state="ENTRY_READY")

        return None
