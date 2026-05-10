"""Domain models for strategy orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class SignalCandidate:
    source: str
    direction: str
    entry: float
    sl: float
    tp1: float
    tp2: float
    tp3: float
    rr: float
    score: int = 0
    grade: str = "C"
    confidence: int = 0
    lot_size: float = 0.0
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    setup_tags: list[str] = field(default_factory=list)
    tier: str = "TIER_3"
    lifecycle_state: str = "ENTRY_SIGNAL"
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class DecisionDebug:
    active_sources: list[str] = field(default_factory=list)
    candidate_count: int = 0
    buy_candidate_count: int = 0
    sell_candidate_count: int = 0
    best_buy: Optional[SignalCandidate] = None
    best_sell: Optional[SignalCandidate] = None
    conflict_detected: bool = False
    conflict_reason: str = ""
    risk_checked: bool = False
    risk_passed: bool = False
    risk_rejection_reason: str = ""
    final_action: str = "NO_TRADE"
    final_reason: str = ""


@dataclass
class FinalDecision:
    action: str
    signal: Optional[SignalCandidate]
    reason: str
    active_sources: list[str] = field(default_factory=list)
    candidate_count: int = 0
    conflict_detected: bool = False
    permission: bool = False
    debug: DecisionDebug = field(default_factory=DecisionDebug)
