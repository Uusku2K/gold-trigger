from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class RangeToBigSellSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="RANGE_TO_BIG_SELL")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        cond = context.breakout_down and context.bos_down and context.fibo_sell_zone and context.bearish_trigger
        if not cond:
            return None
        return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_high, tp1=context.range_low, tp2=context.price - 8, tp3=context.price - 14, rr=2.2, reasons=["Range breakout down","BOS down","Fibo sell zone","Bearish trigger"], setup_tags=["range","breakout"])
