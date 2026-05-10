"""Validate forward-test operation safety and no-regression constraints."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import settings
import core.bot_loop as bot_loop_module
from core.bot_loop import BotLoop
from core.context import MarketContext
from execution.paper_executor import PaperExecutor
from journal.paper_trade_journal import PaperTradeJournal
from journal.setup_state_store import SetupStateStore
from risk.risk_manager import RiskManager
from strategy.decision_engine import DecisionEngine
from strategy.models import DecisionDebug, FinalDecision, SignalCandidate


def _fake_context() -> MarketContext:
    return MarketContext(
        symbol=settings.SYMBOL,
        timeframe=settings.TIMEFRAME,
        session="OFF_SESSION",
        market_state="RANGE",
        price=2300.0,
        spread_points=12.0,
        volatility_state="NORMAL",
    )


def _fake_candles(stale: bool) -> pd.DataFrame:
    now = datetime.utcnow() - (timedelta(minutes=20) if stale else timedelta(seconds=5))
    ts = int(now.timestamp())
    rows = []
    for i in range(200):
        t = ts - (199 - i) * 60
        rows.append({"time": t, "open": 2300.0, "high": 2301.0, "low": 2299.0, "close": 2300.2, "tick_volume": 100})
    return pd.DataFrame(rows)


def _build_signal() -> SignalCandidate:
    return SignalCandidate(
        source="TEST_SOURCE",
        direction="BUY",
        entry=2300.0,
        sl=2299.0,
        tp1=2302.0,
        tp2=2303.0,
        tp3=2304.0,
        rr=2.0,
        score=10,
        grade="A",
        confidence=80,
        reasons=["validation"],
    )


def main() -> None:
    errors: list[str] = []

    # 1) Config safety
    if not settings.PAPER_TRADE_MODE:
        errors.append("PAPER_TRADE_MODE must be true")
    if settings.ENABLE_AUTO_TRADE:
        errors.append("ENABLE_AUTO_TRADE must be false")
    if not settings.FORWARD_TEST_ENABLED:
        errors.append("FORWARD_TEST_ENABLED must be true")
    if not settings.FORWARD_RUN_MODE:
        errors.append("FORWARD_RUN_MODE must be true")
    if not settings.ENABLE_TELEGRAM:
        errors.append("ENABLE_TELEGRAM must be true")

    real_execution_allowed = settings.ENABLE_AUTO_TRADE and (not settings.PAPER_TRADE_MODE)
    if real_execution_allowed:
        errors.append("Real execution is allowed; expected disabled for forward mode")

    # 2) Writable checks
    setup_store = SetupStateStore()
    journal = PaperTradeJournal()
    paper_exec = PaperExecutor(journal, setup_store)

    if not journal.is_writable():
        errors.append("Journal is not writable")
    if not setup_store.is_writable():
        errors.append("Setup state store is not writable")
    if not paper_exec.is_writable():
        errors.append("Paper executor storage is not writable")

    # Forward summary writable
    try:
        summary = journal.write_forward_summary(duplicate_blocked_count=0)
        if not isinstance(summary, dict):
            errors.append("Forward summary write did not return dict")
    except Exception as ex:
        errors.append(f"Forward summary write failed: {ex}")

    # 3) DecisionEngine contract
    try:
        engine = DecisionEngine(RiskManager())
        decision = engine.decide(_fake_context(), [], [])
        if not isinstance(decision, FinalDecision):
            errors.append("DecisionEngine did not return FinalDecision")
    except Exception as ex:
        errors.append(f"DecisionEngine contract check failed: {ex}")

    # 4) Paper executor must not place real MT5 orders
    pe_src = Path("execution/paper_executor.py").read_text(encoding="utf-8")
    if "order_send" in pe_src:
        errors.append("PaperExecutor contains MT5 order_send call")

    # 5) Runtime behavior checks in one-cycle mode
    bot = BotLoop()
    bot.telegram.send = lambda text: None  # avoid outbound messages

    # Monkeypatch helpers for deterministic validation.
    bot_loop_module.validate_candles = lambda candles: (True, "")
    bot_loop_module.route_sources = lambda ctx: []
    bot.builder.build = lambda *args, **kwargs: _fake_context()

    # 5a) Market closed should not create paper trades.
    bot.fetcher.fetch = lambda *args, **kwargs: _fake_candles(stale=True)
    bot._infer_market_status = lambda now: "CLOSED"
    before_records = len(bot.paper_journal.current_records())
    before_open = len(bot.paper_executor.open_positions)
    closed_text = bot.run_once()
    after_records = len(bot.paper_journal.current_records())
    after_open = len(bot.paper_executor.open_positions)

    if "Market closed" not in closed_text:
        errors.append("Closed market did not return reason 'Market closed'")
    if after_records != before_records or after_open != before_open:
        errors.append("Market closed flow created paper trades or open positions")

    # 5b) Open market + stale candles should block entries.
    bot.fetcher.fetch = lambda *args, **kwargs: _fake_candles(stale=True)
    bot._infer_market_status = lambda now: "OPEN"
    fake_signal = _build_signal()
    bot.decision_engine.decide = lambda ctx, cands, srcs: FinalDecision(
        action="SIGNAL",
        signal=fake_signal,
        reason="validation-signal",
        debug=DecisionDebug(final_action="SIGNAL", final_reason="validation-signal"),
    )

    before_records = len(bot.paper_journal.current_records())
    before_open = len(bot.paper_executor.open_positions)
    stale_text = bot.run_once()
    after_records = len(bot.paper_journal.current_records())
    after_open = len(bot.paper_executor.open_positions)

    if "Stale candles / data feed issue" not in stale_text:
        errors.append("Open stale candles did not block entries with expected reason")
    if after_records != before_records or after_open != before_open:
        errors.append("Stale open-market flow created paper trades")

    # 6) Auto execution guard in source logic
    bot_loop_src = Path("core/bot_loop.py").read_text(encoding="utf-8")
    expected_guard = "if decision.action == \"EXECUTE\" and settings.ENABLE_AUTO_TRADE and not settings.PAPER_TRADE_MODE"
    if expected_guard not in bot_loop_src:
        errors.append("Execution guard condition was changed unexpectedly")

    # Print result
    if errors:
        print("FORWARD MODE VALIDATION FAILED")
        for i, err in enumerate(errors, start=1):
            print(f"{i}. {err}")
        raise SystemExit(1)

    print("FORWARD MODE VALIDATION PASSED")


if __name__ == "__main__":
    main()
