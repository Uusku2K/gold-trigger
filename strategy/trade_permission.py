"""Trade permission bridge."""

from __future__ import annotations

from core.context import MarketContext
from strategy.models import SignalCandidate
from risk.risk_manager import RiskManager


def allow_trade(risk: RiskManager, c: SignalCandidate, ctx: MarketContext) -> tuple[bool, str]:
    return risk.approve(c, ctx)
