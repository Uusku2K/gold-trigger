from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class SessionOpenExpansionSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="SESSION_OPEN_EXPANSION")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        session_ok = context.session in {"LONDON", "NEW_YORK", "LONDON_NEWYORK"}
        if not session_ok:
            return None

        if context.breakout_up and context.displacement_up and context.fibo_buy_zone:
            if context.bullish_trigger or context.retest_hold:
                return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 2.0, tp2=context.previous_day_high, tp3=context.weekly_high, rr=2.3, reasons=["Session open expansion up","Displacement up","Fibo pullback"], setup_tags=["session","expansion"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="BUY", entry=context.price, sl=context.range_midline, tp1=context.range_high + 2.0, tp2=context.previous_day_high, tp3=context.weekly_high, rr=1.8, reasons=["Session open expansion up","Waiting trigger"], setup_tags=["session","expansion"], lifecycle_state="ENTRY_READY")

        if context.breakout_down and context.displacement_down and context.fibo_sell_zone:
            if context.bearish_trigger or context.retest_hold:
                return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 2.0, tp2=context.previous_day_low, tp3=context.weekly_low, rr=2.3, reasons=["Session open expansion down","Displacement down","Fibo pullback"], setup_tags=["session","expansion"], lifecycle_state="ENTRY_SIGNAL")
            return SignalCandidate(source=self.source, direction="SELL", entry=context.price, sl=context.range_midline, tp1=context.range_low - 2.0, tp2=context.previous_day_low, tp3=context.weekly_low, rr=1.8, reasons=["Session open expansion down","Waiting trigger"], setup_tags=["session","expansion"], lifecycle_state="ENTRY_READY")

        return None
