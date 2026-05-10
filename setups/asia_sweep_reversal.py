from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class AsiaSweepReversalSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="ASIA_SWEEP_REVERSAL")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if context.asia_high_sweep:
            if context.choch_down and context.fibo_sell_zone and context.bearish_trigger:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.asia_high + 1.0, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=2.8, reasons=["Asia high sweep","CHoCH down","Fibo sell zone","Bearish trigger"], setup_tags=["sweep","reversal"], lifecycle_state="ENTRY_SIGNAL")
            if context.choch_down and context.fibo_sell_zone:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.asia_high + 1.0, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=1.9, reasons=["Asia high sweep","CHoCH down","Fibo sell zone","Waiting bearish trigger"], setup_tags=["sweep","reversal"], lifecycle_state="ENTRY_READY")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.asia_high + 1.0, tp1=context.range_midline, tp2=context.range_low, tp3=context.previous_day_low, rr=1.6, reasons=["Asia high sweep","Setup forming"], setup_tags=["sweep","reversal"], lifecycle_state="PREPARE")

        if context.asia_low_sweep:
            if context.choch_up and context.fibo_buy_zone and context.bullish_trigger:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.asia_low - 1.0, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=2.8, reasons=["Asia low sweep","CHoCH up","Fibo buy zone","Bullish trigger"], setup_tags=["sweep","reversal"], lifecycle_state="ENTRY_SIGNAL")
            if context.choch_up and context.fibo_buy_zone:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.asia_low - 1.0, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=1.9, reasons=["Asia low sweep","CHoCH up","Fibo buy zone","Waiting bullish trigger"], setup_tags=["sweep","reversal"], lifecycle_state="ENTRY_READY")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.asia_low - 1.0, tp1=context.range_midline, tp2=context.range_high, tp3=context.previous_day_high, rr=1.6, reasons=["Asia low sweep","Setup forming"], setup_tags=["sweep","reversal"], lifecycle_state="PREPARE")
        return None
