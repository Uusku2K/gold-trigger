"""Backtest Runner - MT5 historical replay with robustness and stress analysis."""

from __future__ import annotations

import csv
import json
import logging
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import statistics
import sys
from typing import Dict, Iterable, List

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import settings
from core.context_builder import ContextBuilder
from data.mt5_client import MT5Client
from risk.risk_manager import RiskManager
from setups.setup_registry import SetupRegistry
from strategy.decision_engine import DecisionEngine
from strategy.source_router import route_sources

logger = logging.getLogger(__name__)


@dataclass
class TradeEvent:
    date: str
    source: str
    grade: str
    session: str
    direction: str
    pnl_r: float
    is_win: bool
    is_loss: bool
    is_breakeven: bool
    entry_index: int


class BacktestRunner:
    """Run candle-by-candle backtest and produce detailed robustness reports."""

    def __init__(self, symbol: str = "XAUUSD", timeframe: str = "M1"):
        self.symbol = symbol
        self.timeframe = timeframe

        self.mt5 = MT5Client()
        connected = self.mt5.connect()
        if not connected:
            raise RuntimeError("MT5 connection failed. Check terminal and credentials.")

        self.builder = ContextBuilder(self.mt5)
        self.registry = SetupRegistry()
        self.risk = RiskManager()
        self.decision_engine = DecisionEngine(self.risk)

    def _evaluate_outcome(self, signal, future_df: pd.DataFrame) -> float:
        """Return pnl in R: win -> rr, loss -> -1, unresolved -> 0."""
        if future_df.empty:
            return 0.0

        for _, row in future_df.iterrows():
            high = float(row["high"])
            low = float(row["low"])

            if signal.direction == "BUY":
                if low <= signal.sl:
                    return -1.0
                if high >= signal.tp1:
                    return float(signal.rr)
            else:
                if high >= signal.sl:
                    return -1.0
                if low <= signal.tp1:
                    return float(signal.rr)

        return 0.0

    def _estimate_bar_count(self, days: int) -> int:
        minutes_per_bar = {
            "M1": 1,
            "M5": 5,
            "M15": 15,
            "H1": 60,
            "H4": 240,
        }.get(self.timeframe, 1)
        bars = int((days * 24 * 60) / minutes_per_bar)
        return bars + 200

    def _fetch_history(self, days: int) -> tuple[pd.DataFrame, datetime]:
        end_dt = datetime.utcnow()
        start_dt = end_dt - timedelta(days=days)

        rates = self.mt5.copy_rates_range(self.symbol, self.timeframe, start_dt, end_dt)
        if not rates:
            estimate = self._estimate_bar_count(days)
            if estimate >= 90000:
                rates = self.mt5.copy_rates_last(self.symbol, self.timeframe, estimate)
            else:
                rates = self.mt5.copy_rates(self.symbol, self.timeframe, estimate)

        if not rates:
            raise RuntimeError("No MT5 historical rates returned for requested range.")

        df = pd.DataFrame(rates).sort_values("time").reset_index(drop=True)
        return df, end_dt

    @staticmethod
    def _profit_factor(gross_profit: float, gross_loss: float) -> float:
        if gross_loss > 0:
            return gross_profit / gross_loss
        return gross_profit if gross_profit > 0 else 0.0

    @staticmethod
    def _max_drawdown_r(pnls: Iterable[float]) -> float:
        peak = 0.0
        equity = 0.0
        max_dd = 0.0
        for p in pnls:
            equity += p
            if equity > peak:
                peak = equity
            dd = peak - equity
            if dd > max_dd:
                max_dd = dd
        return max_dd

    @staticmethod
    def _normalize_session(raw_session: str) -> str:
        s = (raw_session or "OFF_SESSION").upper()
        if s in {"ASIA"}:
            return "ASIA"
        if s in {"LONDON", "LONDON_NEWYORK"}:
            return "LONDON"
        if s in {"NEW_YORK", "NEWYORK", "NY"}:
            return "NY"
        return "OFF"

    @staticmethod
    def _normalize_grade(raw_grade: str) -> str:
        g = (raw_grade or "C").upper()
        if g in {"A+", "A", "B+", "B"}:
            return g
        return "C"

    @staticmethod
    def _grade_bucket(grade: str) -> str:
        if grade == "A+":
            return "A+"
        if grade == "A":
            return "A"
        if grade in {"B", "B+"}:
            return "B/B+"
        return "C"

    def _apply_cost(self, trade: TradeEvent, cost_points: float) -> float:
        if trade.is_win:
            return trade.pnl_r - (cost_points / 100.0)
        if trade.is_loss:
            return trade.pnl_r - (cost_points / 200.0)
        return trade.pnl_r

    def _build_source_breakdown(self, trades: List[TradeEvent], trading_days: int) -> Dict[str, Dict]:
        by_source: dict[str, List[TradeEvent]] = defaultdict(list)
        for t in trades:
            by_source[t.source].append(t)

        breakdown: Dict[str, Dict] = {}
        for source, rows in sorted(by_source.items(), key=lambda x: len(x[1]), reverse=True):
            pnls = [t.pnl_r for t in rows]
            wins = sum(1 for t in rows if t.is_win)
            losses = sum(1 for t in rows if t.is_loss)
            breakeven = sum(1 for t in rows if t.is_breakeven)
            gp = sum(p for p in pnls if p > 0)
            gl = sum(abs(p) for p in pnls if p < 0)
            total_r = sum(pnls)
            trades_count = len(rows)
            breakdown[source] = {
                "source": source,
                "trades": trades_count,
                "wins": wins,
                "losses": losses,
                "breakeven": breakeven,
                "win_rate": round((wins / trades_count * 100.0) if trades_count else 0.0, 2),
                "gross_profit_r": round(gp, 2),
                "gross_loss_r": round(gl, 2),
                "total_r": round(total_r, 2),
                "avg_r": round((total_r / trades_count) if trades_count else 0.0, 4),
                "profit_factor": round(self._profit_factor(gp, gl), 2),
                "max_drawdown_r": round(self._max_drawdown_r(pnls), 2),
                "trades_per_day": round(trades_count / max(1, trading_days), 3),
            }
        return breakdown

    def _build_grade_breakdown(self, trades: List[TradeEvent]) -> Dict[str, Dict]:
        by_grade: dict[str, List[TradeEvent]] = defaultdict(list)
        by_grade_source: dict[str, Counter[str]] = defaultdict(Counter)

        for t in trades:
            bucket = self._grade_bucket(t.grade)
            by_grade[bucket].append(t)
            by_grade_source[bucket][t.source] += 1

        result: Dict[str, Dict] = {}
        for bucket in ["A+", "A", "B/B+"]:
            rows = by_grade.get(bucket, [])
            pnls = [t.pnl_r for t in rows]
            gp = sum(p for p in pnls if p > 0)
            gl = sum(abs(p) for p in pnls if p < 0)
            trades_count = len(rows)
            total_r = sum(pnls)
            result[bucket] = {
                "trades": trades_count,
                "source_by_grade": dict(by_grade_source.get(bucket, {})),
                "total_r": round(total_r, 2),
                "profit_factor": round(self._profit_factor(gp, gl), 2),
                "avg_r": round((total_r / trades_count) if trades_count else 0.0, 4),
            }
        return result

    def _build_session_breakdown(self, trades: List[TradeEvent]) -> Dict[str, Dict]:
        by_session: dict[str, List[TradeEvent]] = defaultdict(list)
        for t in trades:
            by_session[t.session].append(t)

        result: Dict[str, Dict] = {}
        for session in ["ASIA", "LONDON", "NY", "OFF"]:
            rows = by_session.get(session, [])
            pnls = [t.pnl_r for t in rows]
            gp = sum(p for p in pnls if p > 0)
            gl = sum(abs(p) for p in pnls if p < 0)
            total_r = sum(pnls)
            trades_count = len(rows)
            wins = sum(1 for t in rows if t.is_win)
            result[session] = {
                "trades": trades_count,
                "win_rate": round((wins / trades_count * 100.0) if trades_count else 0.0, 2),
                "profit_factor": round(self._profit_factor(gp, gl), 2),
                "total_r": round(total_r, 2),
                "avg_r": round((total_r / trades_count) if trades_count else 0.0, 4),
            }
        return result

    def _build_direction_breakdown(self, trades: List[TradeEvent]) -> Dict[str, Dict]:
        by_dir: dict[str, List[TradeEvent]] = defaultdict(list)
        for t in trades:
            by_dir[t.direction].append(t)

        result: Dict[str, Dict] = {}
        for direction in ["BUY", "SELL"]:
            rows = by_dir.get(direction, [])
            pnls = [t.pnl_r for t in rows]
            gp = sum(p for p in pnls if p > 0)
            gl = sum(abs(p) for p in pnls if p < 0)
            total_r = sum(pnls)
            trades_count = len(rows)
            wins = sum(1 for t in rows if t.is_win)
            result[direction] = {
                "trades": trades_count,
                "win_rate": round((wins / trades_count * 100.0) if trades_count else 0.0, 2),
                "profit_factor": round(self._profit_factor(gp, gl), 2),
                "total_r": round(total_r, 2),
                "avg_r": round((total_r / trades_count) if trades_count else 0.0, 4),
            }
        return result

    def _build_daily_report(self, trades: List[TradeEvent]) -> List[Dict]:
        by_day: dict[str, List[TradeEvent]] = defaultdict(list)
        for t in trades:
            by_day[t.date].append(t)

        report: List[Dict] = []
        cumulative = 0.0
        for day in sorted(by_day.keys()):
            rows = by_day[day]
            pnls = [t.pnl_r for t in rows]
            total_r = sum(pnls)
            cumulative += total_r
            intraday_dd = self._max_drawdown_r(pnls)
            report.append(
                {
                    "date": day,
                    "trades": len(rows),
                    "wins": sum(1 for t in rows if t.is_win),
                    "losses": sum(1 for t in rows if t.is_loss),
                    "total_r": round(total_r, 2),
                    "cumulative_r": round(cumulative, 2),
                    "max_intraday_drawdown_r": round(intraday_dd, 2),
                    "best_trade_r": round(max(pnls) if pnls else 0.0, 2),
                    "worst_trade_r": round(min(pnls) if pnls else 0.0, 2),
                }
            )
        return report

    def _rolling_worst(self, daily_report: List[Dict], window: int) -> Dict:
        if len(daily_report) < window:
            return {"window": window, "start": None, "end": None, "total_r": 0.0}

        worst_total = float("inf")
        worst_start = 0
        vals = [d["total_r"] for d in daily_report]

        current = sum(vals[:window])
        worst_total = current
        worst_start = 0

        for i in range(window, len(vals)):
            current += vals[i] - vals[i - window]
            if current < worst_total:
                worst_total = current
                worst_start = i - window + 1

        return {
            "window": window,
            "start": daily_report[worst_start]["date"],
            "end": daily_report[worst_start + window - 1]["date"],
            "total_r": round(worst_total, 2),
        }

    def _build_stability_metrics(self, trades: List[TradeEvent], daily_report: List[Dict]) -> Dict:
        max_consec_losses = 0
        max_consec_wins = 0
        cur_losses = 0
        cur_wins = 0

        for t in trades:
            if t.is_win:
                cur_wins += 1
                cur_losses = 0
            elif t.is_loss:
                cur_losses += 1
                cur_wins = 0
            else:
                cur_losses = 0
                cur_wins = 0

            if cur_losses > max_consec_losses:
                max_consec_losses = cur_losses
            if cur_wins > max_consec_wins:
                max_consec_wins = cur_wins

        day_r = [d["total_r"] for d in daily_report]
        best_day = max(daily_report, key=lambda x: x["total_r"], default=None)
        worst_day = min(daily_report, key=lambda x: x["total_r"], default=None)

        return {
            "max_consecutive_losses": max_consec_losses,
            "max_consecutive_wins": max_consec_wins,
            "worst_3_day_period": self._rolling_worst(daily_report, 3),
            "worst_5_day_period": self._rolling_worst(daily_report, 5),
            "best_day": best_day,
            "worst_day": worst_day,
            "average_daily_r": round((sum(day_r) / len(day_r)) if day_r else 0.0, 4),
            "median_daily_r": round(statistics.median(day_r) if day_r else 0.0, 4),
        }

    def _build_robustness_filters(self, source_breakdown: Dict[str, Dict], session_breakdown: Dict[str, Dict]) -> Dict:
        disable_candidates: List[Dict] = []
        strict_mode_candidates: List[Dict] = []

        for source, row in source_breakdown.items():
            if row["trades"] > 20 and row["profit_factor"] < 1.2:
                disable_candidates.append(
                    {
                        "source": source,
                        "reason": "PF < 1.2 and trades > 20",
                        "profit_factor": row["profit_factor"],
                        "trades": row["trades"],
                    }
                )
            if row["trades"] > 20 and row["avg_r"] < 0:
                disable_candidates.append(
                    {
                        "source": source,
                        "reason": "avg_r < 0 and trades > 20",
                        "avg_r": row["avg_r"],
                        "trades": row["trades"],
                    }
                )

        for session, row in session_breakdown.items():
            if row["profit_factor"] < 1.2:
                strict_mode_candidates.append(
                    {
                        "session": session,
                        "reason": "PF < 1.2",
                        "profit_factor": row["profit_factor"],
                    }
                )

        return {
            "disable_candidates": disable_candidates,
            "strict_mode_candidates": strict_mode_candidates,
        }

    def _summarize_segment(self, trades: List[TradeEvent]) -> Dict:
        if not trades:
            return {
                "trades": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "total_r": 0.0,
                "max_dd_r": 0.0,
                "trades_per_day": 0.0,
            }

        gp = sum(t.pnl_r for t in trades if t.pnl_r > 0)
        gl = sum(abs(t.pnl_r) for t in trades if t.pnl_r < 0)
        total_r = sum(t.pnl_r for t in trades)
        wins = sum(1 for t in trades if t.is_win)
        days = len({t.date for t in trades})
        return {
            "trades": len(trades),
            "win_rate": round(wins / len(trades) * 100.0, 2),
            "profit_factor": round(self._profit_factor(gp, gl), 2),
            "total_r": round(total_r, 2),
            "max_dd_r": round(self._max_drawdown_r(t.pnl_r for t in trades), 2),
            "trades_per_day": round(len(trades) / max(1, days), 3),
        }

    def _build_oos_split(self, trades: List[TradeEvent], total_bars: int) -> Dict:
        split_idx = int(total_bars * 0.7)
        in_sample = [t for t in trades if t.entry_index <= split_idx]
        out_sample = [t for t in trades if t.entry_index > split_idx]
        return {
            "in_sample_70": self._summarize_segment(in_sample),
            "out_of_sample_30": self._summarize_segment(out_sample),
        }

    def _build_stress_tests(self, raw_trades: List[TradeEvent]) -> Dict:
        scenarios = {
            "raw_mode": 0.0,
            "spread_cost_normal": 1.0,
            "spread_slippage_2_points": 2.0,
            "spread_slippage_5_points": 5.0,
            "spread_slippage_10_points": 10.0,
        }
        result: Dict[str, Dict] = {}

        for name, cost_points in scenarios.items():
            adjusted = [
                TradeEvent(
                    date=t.date,
                    source=t.source,
                    grade=t.grade,
                    session=t.session,
                    direction=t.direction,
                    pnl_r=self._apply_cost(t, cost_points),
                    is_win=t.is_win,
                    is_loss=t.is_loss,
                    is_breakeven=t.is_breakeven,
                    entry_index=t.entry_index,
                )
                for t in raw_trades
            ]
            result[name] = self._summarize_segment(adjusted)

        return result

    def run_last_n_days(self, days: int = 90, account_size: float = 1000.0) -> Dict:
        df, end_dt = self._fetch_history(days)

        min_bars = max(120, settings.CANDLES_LOOKBACK)
        horizon = 30
        replay_step = 1 if self.timeframe == "M1" else 2 if self.timeframe == "M5" else 1

        trade_events: List[TradeEvent] = []
        rejected_by_reason: Counter[str] = Counter()

        equity = account_size
        peak_equity = account_size
        max_drawdown_pct = 0.0

        for i in range(min_bars, len(df) - horizon, replay_step):
            bar_day = datetime.utcfromtimestamp(int(df.iloc[i]["time"])).strftime("%Y-%m-%d")
            self.risk.on_bar(bar_day)

            history = df.iloc[: i + 1].copy()
            ctx = self.builder.build(self.symbol, self.timeframe, history)
            active_sources = route_sources(ctx)

            candidates = []
            for setup in self.registry.active(active_sources):
                candidate = setup.check(ctx)
                if candidate is not None:
                    candidates.append(candidate)

            decision = self.decision_engine.decide(ctx, candidates, active_sources)
            if decision.action not in {"SIGNAL", "EXECUTE"} or decision.signal is None:
                rejected_by_reason[decision.reason] += 1
                continue

            self.risk.register_trade()
            future = df.iloc[i + 1 : i + 1 + horizon]
            pnl_r = self._evaluate_outcome(decision.signal, future)

            is_win = pnl_r > 0
            is_loss = pnl_r < 0
            is_breakeven = pnl_r == 0

            trade_events.append(
                TradeEvent(
                    date=bar_day,
                    source=decision.signal.source,
                    grade=self._normalize_grade(decision.signal.grade),
                    session=self._normalize_session(ctx.session),
                    direction=decision.signal.direction,
                    pnl_r=pnl_r,
                    is_win=is_win,
                    is_loss=is_loss,
                    is_breakeven=is_breakeven,
                    entry_index=i,
                )
            )

            equity += pnl_r
            peak_equity = max(peak_equity, equity)
            dd_pct = ((peak_equity - equity) / peak_equity) * 100 if peak_equity > 0 else 0.0
            max_drawdown_pct = max(max_drawdown_pct, dd_pct)

        total_trades = len(trade_events)
        wins = sum(1 for t in trade_events if t.is_win)
        losses = sum(1 for t in trade_events if t.is_loss)
        gross_profit = sum(t.pnl_r for t in trade_events if t.pnl_r > 0)
        gross_loss = sum(abs(t.pnl_r) for t in trade_events if t.pnl_r < 0)
        total_profit = gross_profit - gross_loss

        trade_days = len({t.date for t in trade_events})
        avg_trades_per_day = total_trades / max(1, trade_days)

        source_breakdown = self._build_source_breakdown(trade_events, max(1, trade_days))
        grade_breakdown = self._build_grade_breakdown(trade_events)
        session_breakdown = self._build_session_breakdown(trade_events)
        direction_breakdown = self._build_direction_breakdown(trade_events)
        daily_report = self._build_daily_report(trade_events)
        stability_metrics = self._build_stability_metrics(trade_events, daily_report)
        robustness_filters = self._build_robustness_filters(source_breakdown, session_breakdown)
        oos_split = self._build_oos_split(trade_events, len(df))
        stress_test = self._build_stress_tests(trade_events)

        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "start_date": datetime.utcfromtimestamp(int(df["time"].iloc[0])).strftime("%Y-%m-%d"),
            "end_date": end_dt.strftime("%Y-%m-%d"),
            "total_candles": len(df),
            "total_trades": total_trades,
            "winning_trades": wins,
            "losing_trades": losses,
            "breakeven_trades": sum(1 for t in trade_events if t.is_breakeven),
            "win_rate": round((wins / total_trades * 100) if total_trades else 0.0, 2),
            "gross_profit_rr": round(gross_profit, 2),
            "gross_loss_rr": round(gross_loss, 2),
            "total_profit_rr": round(total_profit, 2),
            "profit_factor": round(self._profit_factor(gross_profit, gross_loss), 2),
            "max_drawdown_pct": round(max_drawdown_pct, 2),
            "final_equity": round(equity, 2),
            "average_trades_per_day": round(avg_trades_per_day, 2),
            "source_breakdown": source_breakdown,
            "grade_breakdown": grade_breakdown,
            "session_breakdown": session_breakdown,
            "direction_breakdown": direction_breakdown,
            "daily_report": daily_report,
            "stability_metrics": stability_metrics,
            "stress_test": stress_test,
            "robustness_filters": robustness_filters,
            "out_of_sample_split": oos_split,
            "rejected_setups_by_reason": dict(sorted(rejected_by_reason.items(), key=lambda x: x[1], reverse=True)),
        }

    def save_reports(self, results: Dict) -> None:
        reports_dir = ROOT / "backtest" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        summary_path = reports_dir / "latest_summary.json"
        source_csv_path = reports_dir / "source_breakdown.csv"
        daily_csv_path = reports_dir / "daily_report.csv"
        stress_path = reports_dir / "stress_test.json"

        with summary_path.open("w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

        source_fields = [
            "source",
            "trades",
            "wins",
            "losses",
            "breakeven",
            "win_rate",
            "gross_profit_r",
            "gross_loss_r",
            "total_r",
            "avg_r",
            "profit_factor",
            "max_drawdown_r",
            "trades_per_day",
        ]
        with source_csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=source_fields)
            writer.writeheader()
            for _, row in results.get("source_breakdown", {}).items():
                writer.writerow(row)

        daily_fields = [
            "date",
            "trades",
            "wins",
            "losses",
            "total_r",
            "cumulative_r",
            "max_intraday_drawdown_r",
            "best_trade_r",
            "worst_trade_r",
        ]
        with daily_csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=daily_fields)
            writer.writeheader()
            for row in results.get("daily_report", []):
                writer.writerow(row)

        with stress_path.open("w", encoding="utf-8") as f:
            json.dump(results.get("stress_test", {}), f, indent=2)

    def generate_report(self, results: Dict) -> str:
        return f"""
═══════════════════════════════════════════════════
BACKTEST ROBUSTNESS REPORT
═══════════════════════════════════════════════════

Symbol: {results.get('symbol')}
Timeframe: {results.get('timeframe')}
Period: {results.get('start_date')} to {results.get('end_date')}
Total Candles: {results.get('total_candles')}

Total Trades: {results.get('total_trades')}
Winning Trades: {results.get('winning_trades')}
Losing Trades: {results.get('losing_trades')}
Breakeven Trades: {results.get('breakeven_trades')}

Win Rate: {results.get('win_rate', 0):.2f}%
Profit Factor: {results.get('profit_factor', 0):.2f}
Gross Profit (RR): {results.get('gross_profit_rr', 0):.2f}
Gross Loss (RR): {results.get('gross_loss_rr', 0):.2f}
Total Profit (RR): {results.get('total_profit_rr', 0):.2f}
Max Drawdown: {results.get('max_drawdown_pct', 0):.2f}%
Final Equity: {results.get('final_equity', 0):.2f}

Avg Trades/Day: {results.get('average_trades_per_day', 0):.2f}

Source Count: {len(results.get('source_breakdown', {}))}
Session Breakdown: {results.get('session_breakdown', {})}
Direction Breakdown: {results.get('direction_breakdown', {})}

Robustness Filters: {results.get('robustness_filters', {})}
Out-of-Sample: {results.get('out_of_sample_split', {})}

═══════════════════════════════════════════════════
        """


if __name__ == "__main__":
    runner = BacktestRunner(symbol=settings.SYMBOL, timeframe=settings.TIMEFRAME)
    result = runner.run_last_n_days(days=90, account_size=1000.0)
    runner.save_reports(result)
    print(runner.generate_report(result))
