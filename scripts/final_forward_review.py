"""Final 5-day forward review report and recommendation."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = ROOT / "journal"


def _read_json(path: Path, default):
    try:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _daily_reports() -> list[dict]:
    daily_dir = JOURNAL / "daily_forward_reports"
    if not daily_dir.exists():
        return []
    rows: list[dict] = []
    for p in sorted(daily_dir.glob("*.json")):
        rows.append(_read_json(p, {}))
    return [r for r in rows if isinstance(r, dict)]


def _recommendation(summary: dict, daily_rows: list[dict]) -> tuple[str, str]:
    days = int(summary.get("forward_test_day_count", 0))
    trades_per_day = float(summary.get("avg_trades_per_day", 0.0))
    pf = float(summary.get("profit_factor", 0.0))
    total_r = float(summary.get("total_r", 0.0))
    critical = int(summary.get("stop_warnings_count", 0))

    stale_repeats = sum(int(r.get("market_open_stale_events", 0)) for r in daily_rows)
    duplicate_blocks = int(summary.get("duplicate_blocks", 0))
    total_trades = int(summary.get("total_paper_trades", 0))
    duplicate_ratio = (duplicate_blocks / total_trades) if total_trades > 0 else 0.0

    pass_ok = (
        days >= 5
        and 3.0 <= trades_per_day <= 5.0
        and pf >= 1.5
        and total_r > 0
        and critical == 0
        and stale_repeats < 3
        and duplicate_ratio <= 0.4
    )

    fail = (
        (days >= 5 and pf < 1.0)
        or (days >= 5 and total_r < 0)
        or critical > 0
        or stale_repeats >= 3
    )

    if pass_ok:
        return "PASS", "Proceed to Phase 5 Trade Management."
    if fail:
        return "FAIL", "Do not proceed. Review health/risk/source issues."
    return "WATCH", "Continue paper test for 5 more trading days. Do not change strategy yet."


def main() -> None:
    summary = _read_json(JOURNAL / "forward_test_summary.json", {})
    daily_rows = _daily_reports()

    max_daily_dd = 0.0
    market_open_stale_events = 0
    critical_warnings = 0
    for row in daily_rows:
        max_daily_dd = max(max_daily_dd, float(row.get("max_intraday_drawdown_r", 0.0)))
        market_open_stale_events += int(row.get("market_open_stale_events", 0))
        critical_warnings += int(row.get("health_warnings", 0))

    verdict, recommendation = _recommendation(summary, daily_rows)

    print("5-DAY FORWARD REVIEW")
    print(f"- Verdict: {verdict}")
    print(f"- Days Completed: {summary.get('forward_test_day_count', 0)}")
    print(f"- Total Trades: {summary.get('total_paper_trades', 0)}")
    print(f"- Avg Trades/Day: {summary.get('avg_trades_per_day', 0.0)}")
    print(f"- WR: {summary.get('win_rate', 0.0)}")
    print(f"- PF: {summary.get('profit_factor', 0.0)}")
    print(f"- Total R: {summary.get('total_r', 0.0)}")
    print(f"- Avg R: {summary.get('avg_r', 0.0)}")
    print(f"- Best Day: {summary.get('best_day', {})}")
    print(f"- Worst Day: {summary.get('worst_day', {})}")
    print(f"- Max Daily Drawdown: {round(max_daily_dd, 2)}")
    print(f"- Source Breakdown: {summary.get('source_breakdown', {})}")
    print(f"- Session Breakdown: {summary.get('session_breakdown', {})}")
    print(f"- Duplicate Blocks: {summary.get('duplicate_blocks', 0)}")
    print(f"- Missed Trades: {summary.get('missed_trades', 0)}")
    print(f"- Invalidated Setups: {summary.get('invalidated_setups', 0)}")
    print(f"- Expired Setups: {summary.get('expired_setups', 0)}")
    print(f"- Market Open Stale Events: {market_open_stale_events}")
    print(f"- Critical Warnings: {critical_warnings}")
    print("")
    print(recommendation)


if __name__ == "__main__":
    main()
