from __future__ import annotations

from typing import Optional

from core.context import MarketContext
from setups.base_setup import BaseSetup
from strategy.models import SignalCandidate


class StopHuntVReversalSetup(BaseSetup):
    def __init__(self) -> None:
        super().__init__(source="STOP_HUNT_V_REVERSAL")

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        # TODO: Phase 2 implementation. Safe skeleton returns no signal.
        return None
