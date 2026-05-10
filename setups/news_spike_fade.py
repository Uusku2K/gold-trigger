from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class NewsSpikeFadeSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="NEWS_SPIKE_FADE")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        if not context.news_risk:
            return None

        if context.sweep_high and context.choch_down and context.fibo_sell_zone:
            return SignalCandidate(
                source=self.source,
                direction="SELL",
                entry=context.price,
                sl=context.range_high + 1.2,
                tp1=context.range_midline,
                tp2=context.range_low,
                tp3=context.previous_day_low,
                rr=1.7,
                reasons=["News spike fade forming", "High sweep after spike", "Alert-only setup"],
                setup_tags=["news", "fade"],
                lifecycle_state="ENTRY_READY",
            )

        if context.sweep_low and context.choch_up and context.fibo_buy_zone:
            return SignalCandidate(
                source=self.source,
                direction="BUY",
                entry=context.price,
                sl=context.range_low - 1.2,
                tp1=context.range_midline,
                tp2=context.range_high,
                tp3=context.previous_day_high,
                rr=1.7,
                reasons=["News spike fade forming", "Low sweep after spike", "Alert-only setup"],
                setup_tags=["news", "fade"],
                lifecycle_state="ENTRY_READY",
            )

        return None
