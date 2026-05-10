from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class LondonNyFakeoutSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="LONDON_NY_FAKEOUT")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.market_state not in {"RANGE", "FAKEOUT_UP", "FAKEOUT_DOWN"}:
            return None
        if context.sweep_high and context.choch_down and context.bearish_trigger:
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high + 1.0, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=2.4, reasons=["Fakeout above range","CHoCH down","Bearish trigger"], setup_tags=["fakeout"], lifecycle_state="ENTRY_SIGNAL")
        if context.sweep_high and context.choch_down:
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high + 1.0, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=1.9, reasons=["Fakeout above range","CHoCH down","Waiting bearish trigger"], setup_tags=["fakeout"], lifecycle_state="ENTRY_READY")
        if context.sweep_high:
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high + 1.0, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=1.6, reasons=["High sweep in range","Setup forming"], setup_tags=["fakeout"], lifecycle_state="PREPARE")

        if context.sweep_low and context.choch_up and context.bullish_trigger:
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low - 1.0, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=2.4, reasons=["Fakeout below range","CHoCH up","Bullish trigger"], setup_tags=["fakeout"], lifecycle_state="ENTRY_SIGNAL")
        if context.sweep_low and context.choch_up:
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low - 1.0, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=1.9, reasons=["Fakeout below range","CHoCH up","Waiting bullish trigger"], setup_tags=["fakeout"], lifecycle_state="ENTRY_READY")
        if context.sweep_low:
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low - 1.0, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=1.6, reasons=["Low sweep in range","Setup forming"], setup_tags=["fakeout"], lifecycle_state="PREPARE")
        return None
