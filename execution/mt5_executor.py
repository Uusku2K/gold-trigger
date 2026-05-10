"""MT5 executor (execution module only place for orders)."""

from __future__ import annotations

from strategy.models import SignalCandidate


class MT5Executor:
    def execute(self, signal: SignalCandidate) -> tuple[bool, str]:
        # Phase 1 safe behavior: no live order placement by default.
        return False, "Execution stub in Phase 1"
