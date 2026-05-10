"""Historical forward replay using the live/paper pipeline components only."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sys
from typing import Dict

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import settings
from core.context_builder import ContextBuilder
from data.mt5_client import MT5Client
from execution.paper_executor import PaperExecutor
from journal.paper_trade_journal import PaperTradeJournal
from journal.setup_state_store import SetupStateStore
from risk.risk_manager import RiskManager
from setups.setup_registry import SetupRegistry
from strategy.decision_engine import DecisionEngine
from strategy.duplicate_guard import DuplicateGuard
from strategy.source_router import route_sources


@dataclass
class ReplayResult:
    label: str
    summary: Dict
    daily_reports: list[Dict]


def _minutes_per_bar(timeframe: str) -> int:
    return {
        "M1": 1,
        "M5": 5,
        "M15": 15,
        "H1": 60,
        "H4": 240,
    }.get(timeframe, 1)


def _fetch_historical(mt5: MT5Client, symbol: str, timeframe: str, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    rates = mt5.copy_rates_range(symbol, timeframe, start_dt, end_dt)
    if not rates:
        total_minutes = int((end_dt - start_dt).total_seconds() / 60)
        estimate = int(total_minutes / max(1, _minutes_per_bar(timeframe))) + 500
        if estimate >= 90000:
            rates = mt5.copy_rates_last(symbol, timeframe, estimate)
        else:
            rates = mt5.copy_rates(symbol, timeframe, estimate)

    if not rates:
        raise RuntimeError("No MT5 rates available for historical forward replay")

    df = pd.DataFrame(rates).sort_values("time").reset_index(drop=True)
    start_ts = int(start_dt.timestamp())
    end_ts = int(end_dt.timestamp())
    df = df[(df["time"] >= start_ts) & (df["time"] <= end_ts)].reset_index(drop=True)
    if df.empty:
        raise RuntimeError("Historical replay range filter returned 0 candles")
    return df


def _journal_paths(label: str) -> tuple[Path, Path, Path, Path, Path]:
    base = ROOT / "journal"
    if label == "full":
        return (
            base / "replay_paper_trade_journal.jsonl",
            base / "replay_paper_trades.json",
            base / "replay_forward_test_summary.json",
            base / "replay_daily_forward_reports",
            base / "replay_setup_states.json",
        )

    # split mode artifacts
    return (
        base / f"replay_{label}_paper_trade_journal.jsonl",
        base / f"replay_{label}_paper_trades.json",
        base / f"replay_{label}_forward_test_summary.json",
        base / f"replay_{label}_daily_forward_reports",
        base / f"replay_{label}_setup_states.json",
    )


def _reset_replay_files(paths: tuple[Path, Path, Path, Path, Path]) -> None:
    journal_path, paper_path, summary_path, daily_dir, setup_path = paths
    for p in [journal_path, paper_path, summary_path, setup_path]:
        if p.exists():
            p.unlink()
    if daily_dir.exists():
        for f in daily_dir.glob("*.json"):
            f.unlink()


def _run_segment(df: pd.DataFrame, symbol: str, timeframe: str, lookback: int, label: str) -> ReplayResult:
    paths = _journal_paths(label)
    _reset_replay_files(paths)
    journal_path, paper_path, summary_path, daily_dir, setup_path = paths

    mt5 = MT5Client()
    if not mt5.connect():
        raise RuntimeError("MT5 connect failed for historical replay")

    builder = ContextBuilder(mt5)
    registry = SetupRegistry()
    risk = RiskManager()
    decision_engine = DecisionEngine(risk)

    setup_store = SetupStateStore(file_path=setup_path)
    duplicate_guard = DuplicateGuard(setup_store, cooldown_minutes=settings.SIGNAL_DUPLICATE_COOLDOWN_MINUTES)
    paper_journal = PaperTradeJournal(
        journal_path=journal_path,
        paper_trades_path=paper_path,
        summary_path=summary_path,
        daily_dir=daily_dir,
    )
    paper_executor = PaperExecutor(paper_journal, setup_store, expiry_minutes=settings.PAPER_TRADE_EXPIRY_MINUTES)

    duplicate_blocks_by_day: Counter[str] = Counter()
    stale_events_by_day: Counter[str] = Counter()
    health_warnings_by_day: Counter[str] = Counter()
    market_closed_minutes_by_day: defaultdict[str, float] = defaultdict(float)
    market_open_stale_events_by_day: Counter[str] = Counter()
    daily_loss_guard_days: set[str] = set()

    min_bars = max(120, lookback)

    for i in range(min_bars, len(df)):
        history = df.iloc[: i + 1].copy()
        bar_dt = datetime.utcfromtimestamp(int(history.iloc[-1]["time"]))
        day_key = bar_dt.strftime("%Y-%m-%d")

        risk.on_bar(day_key)
        setup_store.mark_expired(bar_dt)
        paper_executor.update_open_positions(history)

        # Replay uses archived bars only; stale/open-market issues are intentionally zero.
        stale_candles = False
        market_status = "OPEN"
        if stale_candles:
            stale_events_by_day[day_key] += 1
            if market_status == "OPEN":
                market_open_stale_events_by_day[day_key] += 1

        ctx = builder.build(symbol, timeframe, history)
        active_sources = route_sources(ctx)

        candidates = []
        for setup in registry.active(active_sources):
            c = setup.check(ctx)
            if c is not None:
                candidates.append(c)
                duplicate_guard.register_prepare(c, state=c.lifecycle_state)

        decision = decision_engine.decide(ctx, candidates, active_sources)
        if decision.action in {"SIGNAL", "EXECUTE"} and decision.signal is not None:
            is_dup, dup_reason, cooldown = duplicate_guard.should_block(decision.signal, now=bar_dt)
            if is_dup:
                duplicate_blocks_by_day[day_key] += 1
                paper_executor.record_missed(
                    decision.signal,
                    ctx,
                    dup_reason,
                    active_sources,
                    next_price=float(history.iloc[-1]["close"]),
                    next_price_time=bar_dt,
                )
            else:
                sid = paper_executor.create_paper_position(
                    decision,
                    ctx,
                    active_sources,
                    next_price=float(history.iloc[-1]["close"]),
                    next_price_time=bar_dt,
                )
                if sid is not None:
                    risk.register_trade()

        today_metrics = paper_journal._metrics_for_day(day_key)
        if float(today_metrics.get("total_r", 0.0)) <= settings.FORWARD_TEST_MAX_DAILY_LOSS_R:
            daily_loss_guard_days.add(day_key)
        if today_metrics.get("consecutive_losses", 0) >= 4:
            health_warnings_by_day[day_key] += 1

    # finalize trailing open positions with remaining final candle updates
    paper_executor.update_open_positions(df)

    state_counts = setup_store.count_all_states()
    stop_warnings_count = int(sum(health_warnings_by_day.values()))
    summary = paper_journal.write_forward_summary(
        duplicate_blocked_count=int(sum(duplicate_blocks_by_day.values())),
        invalidated_setups=state_counts.get("INVALIDATED", 0),
        expired_setups=state_counts.get("EXPIRED", 0),
        stop_warnings_count=stop_warnings_count,
        critical_health_issue=stop_warnings_count > 0,
        daily_loss_guard_triggers=len(daily_loss_guard_days),
        market_open_stale_events=int(sum(market_open_stale_events_by_day.values())),
    )

    # write per-day replay reports
    days = sorted({datetime.utcfromtimestamp(int(t)).strftime("%Y-%m-%d") for t in df["time"].tolist()})
    daily_reports: list[Dict] = []
    for day in days:
        counts = setup_store.count_by_state_for_day(day)
        report = paper_journal.write_daily_report(
            date_key=day,
            duplicate_blocks=int(duplicate_blocks_by_day.get(day, 0)),
            invalidated_setups=counts.get("INVALIDATED", 0),
            expired_setups=counts.get("EXPIRED", 0),
            health_warnings=int(health_warnings_by_day.get(day, 0)),
            stale_candle_events=int(stale_events_by_day.get(day, 0)),
            market_closed_minutes=float(market_closed_minutes_by_day.get(day, 0.0)),
            market_open_stale_events=int(market_open_stale_events_by_day.get(day, 0)),
        )
        daily_reports.append(report)

    return ReplayResult(label=label, summary=summary, daily_reports=daily_reports)


def _max_daily_dd(daily_reports: list[Dict]) -> float:
    if not daily_reports:
        return 0.0
    return max(float(r.get("max_intraday_drawdown_r", 0.0)) for r in daily_reports)


def _print_result(symbol: str, timeframe: str, start_date: str, end_date: str, total_candles: int, result: ReplayResult) -> None:
    summary = result.summary
    stale_events = sum(int(r.get("market_open_stale_events", 0)) for r in result.daily_reports)
    days = len({r.get("date") for r in result.daily_reports})

    print("\nHISTORICAL FORWARD REPLAY RESULT")
    print(f"- Segment: {result.label}")
    print(f"- Symbol: {symbol}")
    print(f"- Timeframe: {timeframe}")
    print(f"- Period: {start_date} -> {end_date}")
    print(f"- Total candles: {total_candles}")
    print(f"- Replay days: {days}")
    print(f"- Paper trades: {summary.get('total_paper_trades', 0)}")
    print(f"- Wins: {summary.get('wins', 0)}")
    print(f"- Losses: {summary.get('losses', 0)}")
    print(f"- Breakeven: {summary.get('breakeven', 0)}")
    print(f"- WR: {summary.get('win_rate', 0.0)}")
    print(f"- PF: {summary.get('profit_factor', 0.0)}")
    print(f"- Total R: {summary.get('total_r', 0.0)}")
    print(f"- Avg R: {summary.get('avg_r', 0.0)}")
    print(f"- Avg trades/day: {summary.get('avg_trades_per_day', 0.0)}")
    print(f"- Max daily DD: {_max_daily_dd(result.daily_reports):.2f}")
    print(f"- Verdict PASS/WATCH/FAIL: {summary.get('current_verdict', 'WATCH')}")
    print(f"- Source breakdown: {summary.get('source_breakdown', {})}")
    print(f"- Session breakdown: {summary.get('session_breakdown', {})}")
    print(f"- Duplicate blocks: {summary.get('duplicate_blocks', 0)}")
    print(f"- Stale/open-market issues: {stale_events}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run historical forward replay through live/paper pipeline")
    parser.add_argument("--split-70-30", action="store_true", help="Run separate in-sample(70)/out-of-sample(30) replay")
    args = parser.parse_args()

    if settings.ENABLE_AUTO_TRADE and not settings.PAPER_TRADE_MODE:
        raise SystemExit("Replay blocked: real execution risk detected")

    symbol = settings.REPLAY_SYMBOL
    timeframe = settings.REPLAY_TIMEFRAME
    lookback = settings.REPLAY_CANDLES_LOOKBACK
    start_date = settings.REPLAY_START_DATE
    end_date = settings.REPLAY_END_DATE

    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")

    mt5 = MT5Client()
    if not mt5.connect():
        raise SystemExit("Replay blocked: MT5 connect failed")

    df = _fetch_historical(mt5, symbol, timeframe, start_dt, end_dt)

    if args.split_70_30:
        split_idx = int(len(df) * 0.7)
        df_in = df.iloc[:split_idx].reset_index(drop=True)
        df_out = df.iloc[split_idx:].reset_index(drop=True)

        in_res = _run_segment(df_in, symbol, timeframe, lookback, "in_sample")
        out_res = _run_segment(df_out, symbol, timeframe, lookback, "out_of_sample")

        combined = {
            "mode": "split_70_30",
            "in_sample": in_res.summary,
            "out_of_sample": out_res.summary,
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "start_date": start_date,
                "end_date": end_date,
                "total_candles": len(df),
            },
        }
        (ROOT / "journal" / "replay_forward_test_summary.json").write_text(json.dumps(combined, indent=2), encoding="utf-8")

        _print_result(symbol, timeframe, start_date, end_date, len(df_in), in_res)
        _print_result(symbol, timeframe, start_date, end_date, len(df_out), out_res)
    else:
        full_res = _run_segment(df, symbol, timeframe, lookback, "full")
        _print_result(symbol, timeframe, start_date, end_date, len(df), full_res)


if __name__ == "__main__":
    main()
