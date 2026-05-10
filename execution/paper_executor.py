"""Paper executor for forward-test validation (no real orders)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd

from core.context import MarketContext
from journal.paper_trade_journal import PaperTradeJournal
from journal.setup_state_store import SetupStateStore
from strategy.models import FinalDecision, SignalCandidate


class PaperExecutor:
    def __init__(self, journal: PaperTradeJournal, state_store: SetupStateStore, expiry_minutes: int = 120) -> None:
        self.journal = journal
        self.state_store = state_store
        self.expiry_minutes = expiry_minutes
        self.open_positions: Dict[str, Dict] = {}

    def is_writable(self) -> bool:
        return self.journal.is_writable() and self.state_store.is_writable()

    @staticmethod
    def _signal_id(signal: SignalCandidate) -> str:
        ts = signal.created_at.strftime("%Y%m%d%H%M%S")
        return f"{signal.source}:{signal.direction}:{ts}:{int(signal.entry*100)}"

    @staticmethod
    def _extract_aligned_sources(signal: SignalCandidate) -> List[str]:
        for reason in signal.reasons:
            if "sources aligned:" in reason:
                right = reason.split("sources aligned:", 1)[1].strip()
                if not right:
                    return [signal.source]
                return [s.strip() for s in right.split(",") if s.strip()]
        return [signal.source]

    def record_missed(
        self,
        signal: SignalCandidate,
        ctx: MarketContext,
        reason: str,
        active_sources: Optional[List[str]] = None,
        next_price: Optional[float] = None,
        next_price_time: Optional[datetime] = None,
    ) -> str:
        sid = self._signal_id(signal)
        live_price = float(next_price) if next_price is not None else float(ctx.price)
        slippage_points = abs(live_price - float(signal.entry)) * 100.0
        payload = {
            "signal_id": sid,
            "created_at": signal.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "signal_created_time": signal.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": ctx.symbol,
            "source": signal.source,
            "all_sources": active_sources or self._extract_aligned_sources(signal),
            "direction": signal.direction,
            "grade": signal.grade,
            "score": signal.score,
            "session": ctx.session,
            "market_state": ctx.market_state,
            "entry": signal.entry,
            "sl": signal.sl,
            "tp1": signal.tp1,
            "tp2": signal.tp2,
            "tp3": signal.tp3,
            "rr": signal.rr,
            "spread_points": ctx.spread_points,
            "trigger_name": ctx.trigger_name,
            "reasons": signal.reasons,
            "entry_reference_price": signal.entry,
            "next_available_price": round(live_price, 5),
            "next_available_time": (next_price_time or datetime.utcnow()).strftime("%Y-%m-%d %H:%M:%S"),
            "slippage_estimate_points": round(slippage_points, 3),
            "status": "MISSED",
            "realized_r": 0.0,
            "miss_reason": reason,
        }
        self.journal.log_signal(payload)
        self.state_store.create_setup(
            setup_id=sid,
            source=signal.source,
            direction=signal.direction,
            zone_low=min(signal.entry, signal.sl),
            zone_high=max(signal.entry, signal.sl),
            state="INVALIDATED",
            created_at=signal.created_at,
            expiry_time=signal.created_at + timedelta(minutes=self.expiry_minutes),
            invalidation_reason=reason,
        )
        return sid

    def create_paper_position(
        self,
        decision: FinalDecision,
        ctx: MarketContext,
        active_sources: Optional[List[str]] = None,
        next_price: Optional[float] = None,
        next_price_time: Optional[datetime] = None,
    ) -> Optional[str]:
        if decision.action not in {"SIGNAL", "EXECUTE"} or decision.signal is None:
            return None

        signal = decision.signal
        sid = self._signal_id(signal)
        live_price = float(next_price) if next_price is not None else float(ctx.price)
        slippage_points = abs(live_price - float(signal.entry)) * 100.0
        payload = {
            "signal_id": sid,
            "created_at": signal.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "signal_created_time": signal.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": ctx.symbol,
            "source": signal.source,
            "all_sources": active_sources or self._extract_aligned_sources(signal),
            "direction": signal.direction,
            "grade": signal.grade,
            "score": signal.score,
            "session": ctx.session,
            "market_state": ctx.market_state,
            "entry": signal.entry,
            "sl": signal.sl,
            "tp1": signal.tp1,
            "tp2": signal.tp2,
            "tp3": signal.tp3,
            "rr": signal.rr,
            "spread_points": ctx.spread_points,
            "trigger_name": ctx.trigger_name,
            "reasons": signal.reasons,
            "entry_reference_price": signal.entry,
            "next_available_price": round(live_price, 5),
            "next_available_time": (next_price_time or datetime.utcnow()).strftime("%Y-%m-%d %H:%M:%S"),
            "slippage_estimate_points": round(slippage_points, 3),
            "status": "OPEN",
            "realized_r": 0.0,
        }
        self.journal.log_signal(payload)

        self.open_positions[sid] = {
            "signal": signal,
            "opened_at": datetime.utcnow(),
            "status": "OPEN",
            "tp1_hit": False,
            "tp2_hit": False,
            "tp3_hit": False,
        }

        self.state_store.create_setup(
            setup_id=sid,
            source=signal.source,
            direction=signal.direction,
            zone_low=min(signal.entry, signal.sl),
            zone_high=max(signal.entry, signal.sl),
            state="OPEN",
            created_at=signal.created_at,
            expiry_time=signal.created_at + timedelta(minutes=self.expiry_minutes),
        )
        return sid

    def _update_status(self, sid: str, status: str, realized_r: float, reason: str = "") -> None:
        self.journal.update_status(sid, status, {"realized_r": round(realized_r, 4), "close_reason": reason})
        final_state = "CLOSED"
        if status == "EXPIRED":
            final_state = "EXPIRED"
        if status == "INVALIDATED":
            final_state = "INVALIDATED"
        self.state_store.update_state(sid, final_state, invalidation_reason=reason)

    def update_open_positions(self, candles: pd.DataFrame) -> None:
        if candles.empty or not self.open_positions:
            self.state_store.mark_expired(datetime.utcnow())
            return

        row = candles.iloc[-1]
        high = float(row["high"])
        low = float(row["low"])
        now = datetime.utcfromtimestamp(int(row["time"])) if "time" in row else datetime.utcnow()

        to_close: List[str] = []
        for sid, pos in self.open_positions.items():
            signal: SignalCandidate = pos["signal"]
            opened_at: datetime = pos["opened_at"]
            status = pos["status"]

            if now >= opened_at + timedelta(minutes=self.expiry_minutes):
                self._update_status(sid, "EXPIRED", 0.0, "time_expiry")
                to_close.append(sid)
                continue

            if signal.direction == "BUY":
                if low <= signal.sl:
                    self._update_status(sid, "SL_HIT", -1.0, "sl_touched")
                    to_close.append(sid)
                    continue
                if high >= signal.tp3:
                    self._update_status(sid, "TP3_HIT", signal.rr, "tp3_touched")
                    to_close.append(sid)
                    continue
                if high >= signal.tp2 and status in {"OPEN", "TP1_HIT"}:
                    pos["status"] = "TP2_HIT"
                    self.journal.update_status(sid, "TP2_HIT", {"realized_r": signal.rr * 0.66})
                    continue
                if high >= signal.tp1 and status == "OPEN":
                    pos["status"] = "TP1_HIT"
                    self.journal.update_status(sid, "TP1_HIT", {"realized_r": signal.rr * 0.33})
                    continue
            else:
                if high >= signal.sl:
                    self._update_status(sid, "SL_HIT", -1.0, "sl_touched")
                    to_close.append(sid)
                    continue
                if low <= signal.tp3:
                    self._update_status(sid, "TP3_HIT", signal.rr, "tp3_touched")
                    to_close.append(sid)
                    continue
                if low <= signal.tp2 and status in {"OPEN", "TP1_HIT"}:
                    pos["status"] = "TP2_HIT"
                    self.journal.update_status(sid, "TP2_HIT", {"realized_r": signal.rr * 0.66})
                    continue
                if low <= signal.tp1 and status == "OPEN":
                    pos["status"] = "TP1_HIT"
                    self.journal.update_status(sid, "TP1_HIT", {"realized_r": signal.rr * 0.33})
                    continue

        for sid in to_close:
            self.open_positions.pop(sid, None)
