"""Persistent setup lifecycle state store for live/paper tracking."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional


ACTIVE_STATES = {"PREPARE", "ENTRY_READY", "ENTRY_SIGNAL", "OPEN"}
INACTIVE_STATES = {"CLOSED", "EXPIRED", "INVALIDATED"}


class SetupStateStore:
    def __init__(self, file_path: Optional[Path] = None) -> None:
        self.file_path = file_path or (Path(__file__).resolve().parent / "setup_states.json")
        self._states: Dict[str, Dict] = {}
        self._load()

    def _load(self) -> None:
        if not self.file_path.exists():
            self._states = {}
            return
        try:
            raw = json.loads(self.file_path.read_text(encoding="utf-8"))
            self._states = raw if isinstance(raw, dict) else {}
        except Exception:
            self._states = {}

    def _save(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.file_path.write_text(json.dumps(self._states, indent=2), encoding="utf-8")

    @staticmethod
    def _now_str(now: Optional[datetime] = None) -> str:
        return (now or datetime.utcnow()).strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _to_dt(value: str) -> datetime:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

    def create_setup(
        self,
        setup_id: str,
        source: str,
        direction: str,
        zone_low: float,
        zone_high: float,
        state: str,
        created_at: Optional[datetime] = None,
        expiry_time: Optional[datetime] = None,
        invalidation_reason: str = "",
    ) -> None:
        now_s = self._now_str(created_at)
        exp_s = self._now_str(expiry_time) if expiry_time else self._now_str((created_at or datetime.utcnow()) + timedelta(minutes=60))
        self._states[setup_id] = {
            "setup_id": setup_id,
            "source": source,
            "direction": direction,
            "zone_low": zone_low,
            "zone_high": zone_high,
            "state": state,
            "created_at": now_s,
            "updated_at": now_s,
            "expiry_time": exp_s,
            "invalidation_reason": invalidation_reason,
        }
        self._save()

    def update_state(self, setup_id: str, state: str, invalidation_reason: str = "") -> None:
        row = self._states.get(setup_id)
        if not row:
            return
        row["state"] = state
        row["updated_at"] = self._now_str()
        if invalidation_reason:
            row["invalidation_reason"] = invalidation_reason
        self._save()

    def mark_expired(self, now: Optional[datetime] = None) -> int:
        now_dt = now or datetime.utcnow()
        changed = 0
        for row in self._states.values():
            if row.get("state") in ACTIVE_STATES:
                try:
                    exp = self._to_dt(row["expiry_time"])
                    if now_dt >= exp:
                        row["state"] = "EXPIRED"
                        row["updated_at"] = self._now_str(now_dt)
                        changed += 1
                except Exception:
                    continue
        if changed:
            self._save()
        return changed

    def find_active_similar(
        self,
        source: str,
        direction: str,
        entry: float,
        cooldown_minutes: int,
        now: Optional[datetime] = None,
    ) -> Optional[Dict]:
        now_dt = now or datetime.utcnow()
        for row in self._states.values():
            if row.get("source") != source or row.get("direction") != direction:
                continue
            if row.get("state") in INACTIVE_STATES:
                continue
            try:
                created_dt = self._to_dt(row["created_at"])
            except Exception:
                continue
            if now_dt - created_dt > timedelta(minutes=cooldown_minutes):
                continue
            zone_low = float(row.get("zone_low", entry))
            zone_high = float(row.get("zone_high", entry))
            if zone_low <= entry <= zone_high:
                return row
        return None

    def rows(self) -> Dict[str, Dict]:
        return dict(self._states)

    def count_all_states(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for row in self._states.values():
            state = str(row.get("state", "UNKNOWN"))
            counts[state] = counts.get(state, 0) + 1
        return counts

    def is_writable(self) -> bool:
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            probe = self.file_path.parent / ".setup_state_write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return True
        except Exception:
            return False

    def count_by_state_for_day(self, date_key: str) -> Dict[str, int]:
        counts = {"INVALIDATED": 0, "EXPIRED": 0}
        for row in self._states.values():
            state = row.get("state", "")
            updated = str(row.get("updated_at", ""))
            if not updated.startswith(date_key):
                continue
            if state in counts:
                counts[state] += 1
        return counts
