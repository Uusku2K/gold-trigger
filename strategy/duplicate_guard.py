"""Duplicate signal protection guard for live/paper mode."""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple

from journal.setup_state_store import SetupStateStore
from strategy.models import SignalCandidate


class DuplicateGuard:
    def __init__(self, state_store: SetupStateStore, cooldown_minutes: int = 60) -> None:
        self.state_store = state_store
        self.cooldown_minutes = cooldown_minutes

    @staticmethod
    def _zone(signal: SignalCandidate) -> tuple[float, float]:
        span = abs(signal.entry - signal.sl)
        zone = max(span * 0.30, 0.20)
        return signal.entry - zone, signal.entry + zone

    @staticmethod
    def _setup_id(signal: SignalCandidate) -> str:
        ts = signal.created_at.strftime("%Y%m%d%H%M%S")
        return f"{signal.source}:{signal.direction}:{ts}:{int(signal.entry*100)}"

    def register_prepare(self, signal: SignalCandidate, state: str = "ENTRY_SIGNAL") -> str:
        low, high = self._zone(signal)
        existing = self.state_store.find_active_similar(
            source=signal.source,
            direction=signal.direction,
            entry=signal.entry,
            cooldown_minutes=self.cooldown_minutes,
            now=signal.created_at,
        )
        if existing is not None:
            sid = existing["setup_id"]
            self.state_store.update_state(sid, state)
            return sid

        sid = self._setup_id(signal)
        self.state_store.create_setup(
            setup_id=sid,
            source=signal.source,
            direction=signal.direction,
            zone_low=low,
            zone_high=high,
            state=state,
            created_at=signal.created_at,
        )
        return sid

    def should_block(self, signal: SignalCandidate, now: Optional[datetime] = None) -> Tuple[bool, str, int]:
        row = self.state_store.find_active_similar(
            source=signal.source,
            direction=signal.direction,
            entry=signal.entry,
            cooldown_minutes=self.cooldown_minutes,
            now=now,
        )
        if row is None:
            return False, "", 0

        created_at = row.get("created_at", "")
        remaining = 0
        try:
            created_dt = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
            now_dt = now or datetime.utcnow()
            elapsed_minutes = int((now_dt - created_dt).total_seconds() // 60)
            remaining = max(0, self.cooldown_minutes - elapsed_minutes)
        except Exception:
            remaining = self.cooldown_minutes

        return True, (
            f"Duplicate blocked: {signal.source} {signal.direction} within cooldown "
            f"({self.cooldown_minutes}m)"
        ), remaining
