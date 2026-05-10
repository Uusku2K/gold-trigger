from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class RangeToBigBuySetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="RANGE_TO_BIG_BUY")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        cond = context.breakout_up and context.bos_up and context.fibo_buy_zone and context.bullish_trigger
        if not cond:
            return None
        return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_low, tp1=context.range_high, tp2=context.price + 8, tp3=context.price + 14, rr=2.2, reasons=["Range breakout up","BOS up","Fibo buy zone","Bullish trigger"], setup_tags=["range","breakout"])
