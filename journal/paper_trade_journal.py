"""Paper trade journal and forward-test summary writer."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from config import settings
from journal.forward_verdict import evaluate_forward_verdict


FINAL_WIN_STATUSES = {"TP1_HIT", "TP2_HIT", "TP3_HIT"}
FINAL_LOSS_STATUSES = {"SL_HIT"}
FINAL_BREAKEVEN_STATUSES = {"EXPIRED", "INVALIDATED", "MISSED"}


class PaperTradeJournal:
    def __init__(
        self,
        journal_path: Optional[Path] = None,
        paper_trades_path: Optional[Path] = None,
        summary_path: Optional[Path] = None,
        daily_dir: Optional[Path] = None,
    ) -> None:
        base = Path(__file__).resolve().parent
        self.journal_path = journal_path or (base / "paper_trade_journal.jsonl")
        self.paper_trades_path = paper_trades_path or (base / "paper_trades.json")
        self.summary_path = summary_path or (base / "forward_test_summary.json")
        self.daily_dir = daily_dir or (base / "daily_forward_reports")
        self.daily_dir.mkdir(parents=True, exist_ok=True)
        self._records: Dict[str, Dict] = {}
        self._load_existing()
        if not self.paper_trades_path.exists():
            self.paper_trades_path.write_text("[]", encoding="utf-8")

    def _load_existing(self) -> None:
        if not self.journal_path.exists():
            return
        for line in self.journal_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                sid = row.get("signal_id")
                if sid:
                    self._records[sid] = row
            except Exception:
                continue

    @staticmethod
    def _now() -> str:
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    def log_signal(self, payload: Dict) -> None:
        sid = payload["signal_id"]
        self._records[sid] = payload
        self._append_line(payload)

    def update_status(self, signal_id: str, status: str, extra: Optional[Dict] = None) -> None:
        row = self._records.get(signal_id)
        if row is None:
            return
        row["status"] = status
        row["updated_at"] = self._now()
        if extra:
            row.update(extra)
        self._append_line(row)

    def _append_line(self, row: Dict) -> None:
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        with self.journal_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=True) + "\n")
        # Keep a compact snapshot for operators.
        self.paper_trades_path.write_text(
            json.dumps(self.current_records(), indent=2),
            encoding="utf-8",
        )

    def current_records(self) -> List[Dict]:
        return list(self._records.values())

    def is_writable(self) -> bool:
        try:
            self.journal_path.parent.mkdir(parents=True, exist_ok=True)
            probe = self.journal_path.parent / ".journal_write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return True
        except Exception:
            return False

    @staticmethod
    def _profit_factor(gp: float, gl: float) -> float:
        if gl > 0:
            return gp / gl
        return gp if gp > 0 else 0.0

    @staticmethod
    def _max_drawdown_r(pnls: List[float]) -> float:
        peak = 0.0
        equity = 0.0
        max_dd = 0.0
        for p in pnls:
            equity += p
            if equity > peak:
                peak = equity
            max_dd = max(max_dd, peak - equity)
        return max_dd

    def _rows_for_day(self, date_key: str) -> List[Dict]:
        rows = self.current_records()
        return [r for r in rows if str(r.get("created_at", "")).startswith(date_key)]

    def get_today_metrics(self) -> Dict:
        today = datetime.utcnow().strftime("%Y-%m-%d")
        return self._metrics_for_day(today)

    def _metrics_for_day(self, date_key: str) -> Dict:
        rows = self._rows_for_day(date_key)
        if not rows:
            return {
                "date": date_key,
                "total_paper_trades": 0,
                "wins": 0,
                "losses": 0,
                "breakeven": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "total_r": 0.0,
                "avg_r": 0.0,
                "max_intraday_drawdown_r": 0.0,
                "trades_by_source": {},
                "trades_by_session": {},
                "best_trade": 0.0,
                "worst_trade": 0.0,
                "consecutive_losses": 0,
                "missed_trades": 0,
            }

        pnls = [float(r.get("realized_r", 0.0)) for r in rows]
        gp = sum(max(x, 0.0) for x in pnls)
        gl = sum(abs(min(x, 0.0)) for x in pnls)
        wins = sum(1 for r in rows if r.get("status") in FINAL_WIN_STATUSES)
        losses = sum(1 for r in rows if r.get("status") in FINAL_LOSS_STATUSES)
        breakeven = sum(1 for r in rows if r.get("status") in FINAL_BREAKEVEN_STATUSES)

        by_source: Dict[str, int] = defaultdict(int)
        by_session: Dict[str, int] = defaultdict(int)
        for r in rows:
            by_source[str(r.get("source", "UNKNOWN"))] += 1
            by_session[str(r.get("session", "OFF"))] += 1

        consecutive_losses = 0
        max_consecutive_losses = 0
        for r in sorted(rows, key=lambda x: x.get("created_at", "")):
            if r.get("status") in FINAL_LOSS_STATUSES:
                consecutive_losses += 1
                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
            else:
                consecutive_losses = 0

        total = len(rows)
        total_r = sum(pnls)
        return {
            "date": date_key,
            "total_paper_trades": total,
            "wins": wins,
            "losses": losses,
            "breakeven": breakeven,
            "win_rate": round((wins / total * 100.0) if total else 0.0, 2),
            "profit_factor": round(self._profit_factor(gp, gl), 2),
            "total_r": round(total_r, 2),
            "avg_r": round((total_r / total) if total else 0.0, 4),
            "max_intraday_drawdown_r": round(self._max_drawdown_r(pnls), 2),
            "trades_by_source": dict(by_source),
            "trades_by_session": dict(by_session),
            "best_trade": round(max(pnls) if pnls else 0.0, 2),
            "worst_trade": round(min(pnls) if pnls else 0.0, 2),
            "consecutive_losses": max_consecutive_losses,
            "missed_trades": sum(1 for r in rows if r.get("status") == "MISSED"),
        }

    def write_daily_report(
        self,
        date_key: str,
        duplicate_blocks: int,
        invalidated_setups: int,
        expired_setups: int,
        health_warnings: int = 0,
        stale_candle_events: int = 0,
        market_closed_minutes: float = 0.0,
        market_open_stale_events: int = 0,
    ) -> Dict:
        report = self._metrics_for_day(date_key)
        report["duplicate_blocks"] = duplicate_blocks
        report["invalidated_setups"] = invalidated_setups
        report["expired_setups"] = expired_setups
        report["health_warnings"] = health_warnings
        report["stale_candle_events"] = stale_candle_events
        report["market_closed_minutes"] = round(market_closed_minutes, 2)
        report["market_open_stale_events"] = market_open_stale_events
        self.daily_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.daily_dir / f"{date_key}.json"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    def get_live_snapshot(self) -> Dict:
        today = datetime.utcnow().strftime("%Y-%m-%d")
        rows = self.current_records()
        open_trades = [
            r
            for r in rows
            if r.get("status") in {"OPEN", "TP1_HIT", "TP2_HIT"}
        ]
        today_rows = [r for r in rows if str(r.get("created_at", "")).startswith(today)]

        today_wins = sum(1 for r in today_rows if r.get("status") in {"TP3_HIT", "TP2_HIT", "TP1_HIT"})
        today_losses = sum(1 for r in today_rows if r.get("status") == "SL_HIT")
        pnl_r = round(sum(float(r.get("realized_r", 0.0)) for r in rows), 2)
        today_total_r = round(sum(float(r.get("realized_r", 0.0)) for r in today_rows), 2)

        return {
            "open_paper_trades": len(open_trades),
            "today_signals": len(today_rows),
            "today_wins": today_wins,
            "today_losses": today_losses,
            "current_paper_pnl_r": pnl_r,
            "today_total_r": today_total_r,
        }

    def write_forward_summary(
        self,
        duplicate_blocked_count: int,
        invalidated_setups: int = 0,
        expired_setups: int = 0,
        stop_warnings_count: int = 0,
        critical_health_issue: bool = False,
        daily_loss_guard_triggers: int = 0,
        market_open_stale_events: int = 0,
    ) -> Dict:
        rows = self.current_records()
        if not rows:
            verdict = evaluate_forward_verdict(
                day_count=0,
                avg_trades_per_day=0.0,
                profit_factor=0.0,
                total_r=0.0,
                critical_health_issue=critical_health_issue,
                minor_warning_count=stop_warnings_count,
                daily_loss_guard_triggers=daily_loss_guard_triggers,
                min_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN,
                max_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX,
                min_pf=settings.FORWARD_TEST_MIN_PF,
                min_days=settings.FORWARD_TEST_MIN_DAYS,
                market_open_stale_events=market_open_stale_events,
            )
            summary = {
                "forward_test_day_count": 0,
                "total_paper_trades": 0,
                "wins": 0,
                "losses": 0,
                "breakeven": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "total_r": 0.0,
                "avg_r": 0.0,
                "avg_trades_per_day": 0.0,
                "best_day": {"date": "N/A", "total_r": 0.0},
                "worst_day": {"date": "N/A", "total_r": 0.0},
                "source_breakdown": {},
                "session_breakdown": {},
                "duplicate_blocks": duplicate_blocked_count,
                "missed_trades": 0,
                "invalidated_setups": invalidated_setups,
                "expired_setups": expired_setups,
                "stop_warnings_count": stop_warnings_count,
                "current_verdict": verdict["verdict"],
                "verdict_reasons": verdict["reasons"],
            }
            self.summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
            return summary

        realized = [r for r in rows if "realized_r" in r]
        total = len(rows)
        wins = sum(1 for r in rows if r.get("status") in FINAL_WIN_STATUSES)
        losses = sum(1 for r in rows if r.get("status") in FINAL_LOSS_STATUSES)
        breakeven = sum(1 for r in rows if r.get("status") in FINAL_BREAKEVEN_STATUSES)

        gp = sum(max(float(r.get("realized_r", 0.0)), 0.0) for r in realized)
        gl = sum(abs(min(float(r.get("realized_r", 0.0)), 0.0)) for r in realized)
        total_r = sum(float(r.get("realized_r", 0.0)) for r in realized)
        pf = (gp / gl) if gl > 0 else (gp if gp > 0 else 0.0)
        wr = (wins / total * 100.0) if total > 0 else 0.0

        days = {str(r.get("created_at", ""))[:10] for r in rows if r.get("created_at")}
        day_count = max(1, len(days))
        trades_per_day = total / day_count

        by_source = defaultdict(lambda: {"trades": 0, "wins": 0, "losses": 0, "total_r": 0.0})
        by_session = defaultdict(lambda: {"trades": 0, "wins": 0, "losses": 0, "total_r": 0.0})
        by_day: Dict[str, float] = defaultdict(float)

        for r in rows:
            src = r.get("source", "UNKNOWN")
            ses = r.get("session", "OFF")
            rr = float(r.get("realized_r", 0.0))
            day = str(r.get("created_at", ""))[:10]
            by_source[src]["trades"] += 1
            by_session[ses]["trades"] += 1
            by_source[src]["total_r"] += rr
            by_session[ses]["total_r"] += rr
            by_day[day] += rr
            if r.get("status") in FINAL_WIN_STATUSES:
                by_source[src]["wins"] += 1
                by_session[ses]["wins"] += 1
            if r.get("status") in FINAL_LOSS_STATUSES:
                by_source[src]["losses"] += 1
                by_session[ses]["losses"] += 1

        sorted_days = sorted(({"date": k, "total_r": round(v, 2)} for k, v in by_day.items()), key=lambda x: x["total_r"])
        best_day = sorted_days[-1] if sorted_days else {"date": "N/A", "total_r": 0.0}
        worst_day = sorted_days[0] if sorted_days else {"date": "N/A", "total_r": 0.0}

        verdict = evaluate_forward_verdict(
            day_count=len(days),
            avg_trades_per_day=trades_per_day,
            profit_factor=pf,
            total_r=total_r,
            critical_health_issue=critical_health_issue,
            minor_warning_count=stop_warnings_count,
            daily_loss_guard_triggers=daily_loss_guard_triggers,
            min_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN,
            max_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX,
            min_pf=settings.FORWARD_TEST_MIN_PF,
            min_days=settings.FORWARD_TEST_MIN_DAYS,
            market_open_stale_events=market_open_stale_events,
        )

        summary = {
            "forward_test_day_count": len(days),
            "total_paper_trades": total,
            "wins": wins,
            "losses": losses,
            "breakeven": breakeven,
            "win_rate": round(wr, 2),
            "profit_factor": round(pf, 2),
            "total_r": round(total_r, 2),
            "avg_r": round((total_r / total) if total else 0.0, 4),
            "avg_trades_per_day": round(trades_per_day, 3),
            "best_day": best_day,
            "worst_day": worst_day,
            "source_breakdown": dict(by_source),
            "session_breakdown": dict(by_session),
            "duplicate_blocks": duplicate_blocked_count,
            "missed_trades": sum(1 for r in rows if r.get("status") == "MISSED"),
            "invalidated_setups": invalidated_setups,
            "expired_setups": expired_setups,
            "stop_warnings_count": stop_warnings_count,
            "current_verdict": verdict["verdict"],
            "verdict_reasons": verdict["reasons"],
            "updated_at": self._now(),
        }

        self.summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary

    def get_forward_progress(
        self,
        critical_health_issue: bool,
        minor_warning_count: int,
        daily_loss_guard_triggers: int,
        market_open_stale_events: int = 0,
    ) -> Dict:
        rows = self.current_records()
        if not rows:
            verdict = evaluate_forward_verdict(
                day_count=0,
                avg_trades_per_day=0.0,
                profit_factor=0.0,
                total_r=0.0,
                critical_health_issue=critical_health_issue,
                minor_warning_count=minor_warning_count,
                daily_loss_guard_triggers=daily_loss_guard_triggers,
                min_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN,
                max_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX,
                min_pf=settings.FORWARD_TEST_MIN_PF,
                min_days=settings.FORWARD_TEST_MIN_DAYS,
                market_open_stale_events=market_open_stale_events,
            )
            return {
                "forward_test_day_count": 0,
                "total_paper_trades": 0,
                "avg_trades_per_day": 0.0,
                "current_pf": 0.0,
                "total_r": 0.0,
                "best_day": {"date": "N/A", "total_r": 0.0},
                "worst_day": {"date": "N/A", "total_r": 0.0},
                "stop_warnings_count": minor_warning_count + (1 if critical_health_issue else 0),
                "forward_target_status": verdict["verdict"],
                "forward_verdict_reasons": verdict["reasons"],
            }

        by_day: Dict[str, List[float]] = defaultdict(list)
        gp = 0.0
        gl = 0.0
        total_r = 0.0
        for r in rows:
            day = str(r.get("created_at", ""))[:10]
            rr = float(r.get("realized_r", 0.0))
            by_day[day].append(rr)
            total_r += rr
            if rr > 0:
                gp += rr
            if rr < 0:
                gl += abs(rr)

        day_totals = [{"date": d, "total_r": round(sum(v), 2)} for d, v in by_day.items()]
        day_totals = sorted(day_totals, key=lambda x: x["total_r"])
        worst_day = day_totals[0] if day_totals else {"date": "N/A", "total_r": 0.0}
        best_day = day_totals[-1] if day_totals else {"date": "N/A", "total_r": 0.0}

        day_count = len(by_day)
        avg_trades_day = len(rows) / max(1, day_count)
        pf = self._profit_factor(gp, gl)

        verdict = evaluate_forward_verdict(
            day_count=day_count,
            avg_trades_per_day=avg_trades_day,
            profit_factor=pf,
            total_r=total_r,
            critical_health_issue=critical_health_issue,
            minor_warning_count=minor_warning_count,
            daily_loss_guard_triggers=daily_loss_guard_triggers,
            min_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN,
            max_trades_per_day=settings.FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX,
            min_pf=settings.FORWARD_TEST_MIN_PF,
            min_days=settings.FORWARD_TEST_MIN_DAYS,
            market_open_stale_events=market_open_stale_events,
        )

        return {
            "forward_test_day_count": day_count,
            "total_paper_trades": len(rows),
            "avg_trades_per_day": round(avg_trades_day, 3),
            "current_pf": round(pf, 2),
            "total_r": round(total_r, 2),
            "best_day": best_day,
            "worst_day": worst_day,
            "stop_warnings_count": minor_warning_count + (1 if critical_health_issue else 0),
            "forward_target_status": verdict["verdict"],
            "forward_verdict_reasons": verdict["reasons"],
        }
