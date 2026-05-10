"""Decision engine is the only final selector."""

from __future__ import annotations

from config.settings import ENABLE_AUTO_TRADE
from core.context import MarketContext
from strategy.confluence_engine import merge_confluence
from strategy.conflict_filter import resolve_conflicts
from strategy.models import DecisionDebug, FinalDecision, SignalCandidate
from strategy.signal_grader import score_candidate
from strategy.trade_permission import allow_trade
from risk.risk_manager import RiskManager


class DecisionEngine:
    def __init__(self, risk_manager: RiskManager) -> None:
        self.risk_manager = risk_manager

    @staticmethod
    def _grade_rank(grade: str) -> int:
        ranks = {"C": 0, "B": 1, "A": 2, "A+": 3}
        return ranks.get(grade, 0)

    def _source_gate(self, candidate: SignalCandidate) -> tuple[bool, bool, str]:
        """Returns: (allowed_for_entry, force_alert_only, reason)"""
        strict_a_sources = {
            "ASIA_SWEEP_REVERSAL",
            "LONDON_NY_FAKEOUT",
            "BREAKOUT_FIBO_PULLBACK",
            "SPIKE_CONTINUATION",
        }

        if candidate.source == "NEWS_SPIKE_FADE":
            return False, True, "NEWS_SPIKE_FADE is alert only"

        if candidate.source == "TREND_RELOAD":
            if candidate.grade in {"A", "A+"}:
                return True, False, "TREND_RELOAD grade A/A+"
            if candidate.grade == "B" and candidate.score >= 8:
                return False, True, "TREND_RELOAD B+ alert"
            return False, False, "TREND_RELOAD requires A or B+ alert"

        if candidate.source in strict_a_sources and candidate.grade not in {"A", "A+"}:
            return False, True, f"{candidate.source} requires grade A for entry"

        return True, False, "Source policy passed"

    def decide(self, context: MarketContext, candidates: list[SignalCandidate], active_sources: list[str]) -> FinalDecision:
        debug = DecisionDebug(
            active_sources=list(active_sources),
            candidate_count=len(candidates),
            buy_candidate_count=sum(1 for c in candidates if c.direction == "BUY"),
            sell_candidate_count=sum(1 for c in candidates if c.direction == "SELL"),
        )

        if not candidates:
            debug.final_action = "NO_TRADE"
            debug.final_reason = "No candidates"
            return FinalDecision(
                action="NO_TRADE",
                signal=None,
                reason="No candidates",
                active_sources=active_sources,
                candidate_count=0,
                debug=debug,
            )

        graded = [score_candidate(c, context) for c in candidates]
        merged = merge_confluence(graded)

        buy_merged = [c for c in merged if c.direction == "BUY"]
        sell_merged = [c for c in merged if c.direction == "SELL"]
        debug.best_buy = sorted(buy_merged, key=lambda x: (x.score, x.rr), reverse=True)[0] if buy_merged else None
        debug.best_sell = sorted(sell_merged, key=lambda x: (x.score, x.rr), reverse=True)[0] if sell_merged else None

        conflict = resolve_conflicts(merged)
        debug.conflict_detected = conflict.conflict
        debug.conflict_reason = conflict.reason
        if not conflict.candidates:
            debug.final_action = "NO_TRADE"
            debug.final_reason = conflict.reason
            return FinalDecision(
                action="NO_TRADE",
                signal=None,
                reason=conflict.reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        best = sorted(conflict.candidates, key=lambda x: (x.score, x.rr), reverse=True)[0]

        # Lifecycle gate.
        if best.lifecycle_state in {"INVALIDATED", "EXPIRED"}:
            debug.final_action = "NO_TRADE"
            debug.final_reason = f"Lifecycle {best.lifecycle_state}"
            return FinalDecision(
                action="NO_TRADE",
                signal=best,
                reason=debug.final_reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        if best.lifecycle_state in {"PREPARE", "ENTRY_READY"} and self._grade_rank(best.grade) >= self._grade_rank("B"):
            debug.final_action = "ALERT_ONLY"
            debug.final_reason = f"Lifecycle {best.lifecycle_state}"
            return FinalDecision(
                action="ALERT_ONLY",
                signal=best,
                reason=debug.final_reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        if best.grade == "C":
            debug.final_action = "NO_TRADE"
            debug.final_reason = "Grade C: no trade"
            return FinalDecision(
                action="NO_TRADE",
                signal=best,
                reason="Grade C: no trade",
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        # RR rule: B alert allowed only if RR >= 1.5
        if best.grade == "B" and best.rr < 1.5:
            debug.final_action = "NO_TRADE"
            debug.final_reason = "B alert rejected: RR < 1.5"
            return FinalDecision(
                action="NO_TRADE",
                signal=best,
                reason=debug.final_reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        if best.grade == "B":
            debug.final_action = "ALERT_ONLY"
            debug.final_reason = "Grade B: alert only"
            return FinalDecision(
                action="ALERT_ONLY",
                signal=best,
                reason="Grade B: alert only",
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        source_allows_entry, force_alert_only, source_reason = self._source_gate(best)
        if force_alert_only:
            debug.final_action = "ALERT_ONLY"
            debug.final_reason = source_reason
            return FinalDecision(
                action="ALERT_ONLY",
                signal=best,
                reason=source_reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        if not source_allows_entry:
            debug.final_action = "NO_TRADE"
            debug.final_reason = source_reason
            return FinalDecision(
                action="NO_TRADE",
                signal=best,
                reason=source_reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        debug.risk_checked = True
        ok, reason = allow_trade(self.risk_manager, best, context)
        debug.risk_passed = ok
        if not ok:
            debug.risk_rejection_reason = reason
        if not ok:
            debug.final_action = "NO_TRADE"
            debug.final_reason = reason
            return FinalDecision(
                action="NO_TRADE",
                signal=best,
                reason=reason,
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                debug=debug,
            )

        if best.grade == "A":
            if best.lot_size <= 0:
                best.lot_size = 0.01
            debug.final_action = "SIGNAL"
            debug.final_reason = "Grade A semi-auto signal"
            return FinalDecision(
                action="SIGNAL",
                signal=best,
                reason="Grade A semi-auto signal",
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                permission=True,
                debug=debug,
            )

        if best.grade == "A+" and ENABLE_AUTO_TRADE:
            if best.lot_size <= 0:
                best.lot_size = 0.03
            debug.final_action = "EXECUTE"
            debug.final_reason = "A+ and auto trade enabled"
            return FinalDecision(
                action="EXECUTE",
                signal=best,
                reason="A+ and auto trade enabled",
                active_sources=active_sources,
                candidate_count=len(candidates),
                conflict_detected=conflict.conflict,
                permission=True,
                debug=debug,
            )

        if best.lot_size <= 0:
            best.lot_size = 0.02
        debug.final_action = "SIGNAL"
        debug.final_reason = "A+ but auto trade disabled"
        return FinalDecision(
            action="SIGNAL",
            signal=best,
            reason="A+ but auto trade disabled",
            active_sources=active_sources,
            candidate_count=len(candidates),
            conflict_detected=conflict.conflict,
            permission=True,
            debug=debug,
        )
