"""Base setup radar contract."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.context import MarketContext
from strategy.models import SignalCandidate


@dataclass
class BaseSetup:
    source: str
    enabled: bool = True

    def check(self, context: MarketContext) -> Optional[SignalCandidate]:
        raise NotImplementedError
