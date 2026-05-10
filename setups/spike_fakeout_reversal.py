from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class SpikeFakeoutReversalSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="SPIKE_FAKEOUT_REVERSAL")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.spike_up and context.sweep_high and context.choch_down and context.bearish_trigger:
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high + 1.2, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=2.6, reasons=["Spike up fakeout","High sweep","CHoCH down"], setup_tags=["spike","reversal"])
        if context.spike_down and context.sweep_low and context.choch_up and context.bullish_trigger:
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low - 1.2, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=2.6, reasons=["Spike down fakeout","Low sweep","CHoCH up"], setup_tags=["spike","reversal"])
        return None
