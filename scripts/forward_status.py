"""Terminal monitor for current forward-test status."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = ROOT / "journal"


def _read_json(path: Path, default):
    try:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _latest_daily_report() -> dict:
    daily_dir = JOURNAL / "daily_forward_reports"
    if not daily_dir.exists():
        return {}
    files = sorted(daily_dir.glob("*.json"))
    if not files:
        return {}
    return _read_json(files[-1], {})


def _last_signal_and_rejection(paper_trades: list[dict]) -> tuple[str, str]:
    if not paper_trades:
        return "N/A", "N/A"

    ordered = sorted(paper_trades, key=lambda r: str(r.get("created_at", "")))
    last = ordered[-1]
    sig = f"{last.get('source', 'N/A')} {last.get('direction', 'N/A')} {last.get('grade', 'N/A')}"

    rejection = last.get("miss_reason") or last.get("close_reason") or "N/A"
    if rejection == "N/A":
        # Walk back for the most recent explicit rejection if available.
        for row in reversed(ordered):
            rej = row.get("miss_reason") or row.get("close_reason")
            if rej:
                rejection = rej
                break
    return sig, rejection


def main() -> None:
    summary = _read_json(JOURNAL / "forward_test_summary.json", {})
    daily = _latest_daily_report()
    paper_trades = _read_json(JOURNAL / "paper_trades.json", [])
    setup_states = _read_json(JOURNAL / "setup_states.json", {})

    if not isinstance(paper_trades, list):
        paper_trades = []
    if not isinstance(setup_states, dict):
        setup_states = {}

    open_statuses = {"OPEN", "TP1_HIT", "TP2_HIT"}
    open_paper_trades = sum(1 for row in paper_trades if row.get("status") in open_statuses)

    today_trades = int(daily.get("total_paper_trades", 0))
    today_wins = int(daily.get("wins", 0))
    today_losses = int(daily.get("losses", 0))
    today_be = int(daily.get("breakeven", 0))
    today_r = float(daily.get("total_r", 0.0))

    last_signal, last_rejection = _last_signal_and_rejection(paper_trades)

    critical_warnings = int(summary.get("stop_warnings_count", 0))
    stale_events = int(daily.get("market_open_stale_events", 0))

    print("FORWARD TEST STATUS")
    print(f"- Verdict: {summary.get('current_verdict', 'WATCH')}")
    print(f"- Forward Days: {summary.get('forward_test_day_count', 0)}")
    print(f"- Total Paper Trades: {summary.get('total_paper_trades', 0)}")
    print(f"- Avg Trades/Day: {summary.get('avg_trades_per_day', 0.0)}")
    print(f"- Current PF: {summary.get('profit_factor', 0.0)}")
    print(f"- Total R: {summary.get('total_r', 0.0)}")
    print(f"- Today Trades: {today_trades}")
    print(f"- Today W/L/BE: {today_wins}/{today_losses}/{today_be}")
    print(f"- Today R: {today_r}")
    print(f"- Open Paper Trades: {open_paper_trades}")
    print(f"- Duplicate Blocks Today: {daily.get('duplicate_blocks', 0)}")
    print(f"- Market Open Stale Events: {stale_events}")
    print(f"- Critical Warnings: {critical_warnings}")
    print(f"- Last Signal: {last_signal}")
    print(f"- Last Rejection: {last_rejection}")


if __name__ == "__main__":
    main()
