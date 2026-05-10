"""Main bot loop."""

from __future__ import annotations

import time
from collections import defaultdict
from collections import Counter
from datetime import datetime

from config import settings
from core.context_builder import ContextBuilder
from data.candle_fetcher import CandleFetcher
from data.candle_validator import validate_candles
from execution.paper_executor import PaperExecutor
from data.mt5_client import MT5Client
from execution.mt5_executor import MT5Executor
from journal.paper_trade_journal import PaperTradeJournal
from journal.setup_state_store import SetupStateStore
from risk.risk_manager import RiskManager
from setups.setup_registry import SetupRegistry
from strategy.decision_engine import DecisionEngine
from strategy.duplicate_guard import DuplicateGuard
from strategy.models import DecisionDebug, FinalDecision
from strategy.source_router import route_sources
from telegram.formatter import prepare_card, signal_card, status_card
from telegram.telegram_bot import TelegramBot


class BotLoop:
    def __init__(self) -> None:
        self.mt5 = MT5Client()
        self.mt5.connect()
        self.fetcher = CandleFetcher(self.mt5)
        self.builder = ContextBuilder(self.mt5)
        self.registry = SetupRegistry()
        self.risk = RiskManager()
        self.decision_engine = DecisionEngine(self.risk)
        self.telegram = TelegramBot(settings.TELEGRAM_TOKEN, settings.TELEGRAM_CHAT_ID, settings.ENABLE_TELEGRAM)
        self.executor = MT5Executor()
        self.setup_store = SetupStateStore()
        self.duplicate_guard = DuplicateGuard(
            self.setup_store,
            cooldown_minutes=settings.SIGNAL_DUPLICATE_COOLDOWN_MINUTES,
        )
        self.paper_journal = PaperTradeJournal()
        self.paper_executor = PaperExecutor(
            self.paper_journal,
            self.setup_store,
            expiry_minutes=settings.PAPER_TRADE_EXPIRY_MINUTES,
        )
        self.duplicate_blocks_count = 0
        self.duplicate_blocks_by_day: Counter[str] = Counter()
        self.last_signal_source = "N/A"
        self.last_rejection_reason = "N/A"
        self.last_duplicate_block_reason = "N/A"
        self.duplicate_cooldown_remaining_minutes = 0
        self.current_day = datetime.utcnow().strftime("%Y-%m-%d")
        self.spread_high_since: datetime | None = None
        self.stale_candles_detected = False
        self.journal_write_failed = False
        self.last_health_checks: dict = {}
        self.market_status = "UNKNOWN"
        self.stale_reason = "Unknown"
        self.warning_level = "info"
        self.daily_loss_guard_trigger_days: set[str] = set()
        self.health_warnings_by_day: Counter[str] = Counter()
        self.stale_candle_events_by_day: Counter[str] = Counter()
        self.market_open_stale_events_by_day: Counter[str] = Counter()
        self.market_closed_minutes_by_day: defaultdict[str, float] = defaultdict(float)

    def get_forward_safety_check(self) -> dict:
        market_status = self._infer_market_status(datetime.utcnow())
        real_execution_allowed = bool(settings.ENABLE_AUTO_TRADE and not settings.PAPER_TRADE_MODE)
        candle_fresh = False
        try:
            candles = self.fetcher.fetch(settings.SYMBOL, settings.TIMEFRAME, settings.CANDLES_LOOKBACK)
            if not candles.empty and "time" in candles.columns:
                last_bar_time = datetime.utcfromtimestamp(int(candles.iloc[-1]["time"]))
                age_seconds = (datetime.utcnow() - last_bar_time).total_seconds()
                max_age = self._timeframe_seconds(settings.TIMEFRAME) + settings.STALE_CANDLE_BUFFER_SECONDS
                candle_fresh = (age_seconds <= max_age) or market_status == "CLOSED"
        except Exception:
            candle_fresh = False

        return {
            "paper_mode": settings.PAPER_TRADE_MODE,
            "auto_trade": settings.ENABLE_AUTO_TRADE,
            "forward_run_mode": settings.FORWARD_RUN_MODE,
            "telegram": settings.ENABLE_TELEGRAM,
            "forward_test": settings.FORWARD_TEST_ENABLED,
            "market_status": market_status,
            "candle_fresh": candle_fresh,
            "real_execution_allowed": real_execution_allowed,
            "journal_writable": self.paper_journal.is_writable(),
            "setup_state_store_writable": self.setup_store.is_writable(),
            "paper_executor_writable": self.paper_executor.is_writable(),
        }

    @staticmethod
    def _timeframe_seconds(tf: str) -> int:
        return {
            "M1": 60,
            "M5": 300,
            "M15": 900,
            "H1": 3600,
            "H4": 14400,
        }.get(tf.upper(), 60)

    def _safe_write_forward_summary(self, stop_warnings_count: int = 0) -> None:
        try:
            state_counts = self.setup_store.count_all_states()
            self.paper_journal.write_forward_summary(
                duplicate_blocked_count=self.duplicate_blocks_count,
                invalidated_setups=state_counts.get("INVALIDATED", 0),
                expired_setups=state_counts.get("EXPIRED", 0),
                stop_warnings_count=stop_warnings_count,
                critical_health_issue=stop_warnings_count > 0 and self.warning_level == "critical",
                daily_loss_guard_triggers=len(self.daily_loss_guard_trigger_days),
                market_open_stale_events=sum(self.market_open_stale_events_by_day.values()),
            )
            self.journal_write_failed = False
        except Exception:
            self.journal_write_failed = True

    def _infer_market_status(self, now_utc: datetime) -> str:
        if not self.mt5.connected:
            return "UNKNOWN"

        wd = now_utc.weekday()  # Mon=0 ... Sun=6
        hhmm = now_utc.hour * 60 + now_utc.minute

        # Heuristic metals schedule for XAUUSD (broker-dependent):
        # closed Sat, Sun before ~22:00 UTC, Fri after ~21:00 UTC, daily short maintenance around 21:55-22:05 UTC.
        if wd == 5:
            return "CLOSED"
        if wd == 6 and hhmm < 22 * 60:
            return "CLOSED"
        if wd == 4 and hhmm >= 21 * 60:
            return "CLOSED"
        if (21 * 60 + 55) <= hhmm <= (22 * 60 + 5):
            return "CLOSED"
        return "OPEN"

    def _daily_rollover_if_needed(self, now_day: str) -> None:
        if now_day == self.current_day:
            return
        prev_day = self.current_day
        state_counts = self.setup_store.count_by_state_for_day(prev_day)
        try:
            self.paper_journal.write_daily_report(
                date_key=prev_day,
                duplicate_blocks=int(self.duplicate_blocks_by_day.get(prev_day, 0)),
                invalidated_setups=state_counts.get("INVALIDATED", 0),
                expired_setups=state_counts.get("EXPIRED", 0),
                health_warnings=int(self.health_warnings_by_day.get(prev_day, 0)),
                stale_candle_events=int(self.stale_candle_events_by_day.get(prev_day, 0)),
                market_closed_minutes=float(self.market_closed_minutes_by_day.get(prev_day, 0.0)),
                market_open_stale_events=int(self.market_open_stale_events_by_day.get(prev_day, 0)),
            )
            self.journal_write_failed = False
        except Exception:
            self.journal_write_failed = True
        self.current_day = now_day

    def _health_checks(self, stale_candles: bool, spread_points: float | None, market_status: str) -> dict:
        telegram_ok = True
        if settings.ENABLE_TELEGRAM:
            telegram_ok = bool(settings.TELEGRAM_TOKEN and settings.TELEGRAM_CHAT_ID)

        spread_available = spread_points is not None
        candle_fresh = (not stale_candles) or market_status == "CLOSED"

        checks = {
            "mt5_connected": bool(self.mt5.connected),
            "candles_fresh": candle_fresh,
            "spread_data_available": spread_available,
            "telegram_available": telegram_ok,
            "journal_writable": self.paper_journal.is_writable(),
            "paper_executor_writable": self.paper_executor.is_writable(),
            "setup_state_store_writable": self.setup_store.is_writable(),
        }
        self.last_health_checks = checks
        return checks

    def _stop_warnings(
        self,
        today_metrics: dict,
        stale_candles: bool,
        spread_too_high_duration: bool,
        market_status: str,
    ) -> list[str]:
        warnings: list[str] = []
        if float(today_metrics.get("total_r", 0.0)) <= settings.FORWARD_TEST_MAX_DAILY_LOSS_R:
            warnings.append("Daily paper loss <= -3R")
        if int(today_metrics.get("consecutive_losses", 0)) >= 4:
            warnings.append("Consecutive paper losses >= 4")
        if spread_too_high_duration and market_status == "OPEN":
            warnings.append("Spread too high for more than 10 minutes")
        if stale_candles and market_status == "OPEN":
            warnings.append("Stale candles detected")
        if self.journal_write_failed:
            warnings.append("Journal write failure")
        return warnings

    def _live_summary(self) -> dict:
        snap = self.paper_journal.get_live_snapshot()
        snap["duplicate_blocks_count"] = self.duplicate_blocks_count
        today = datetime.utcnow().strftime("%Y-%m-%d")
        snap["duplicate_blocks_today"] = int(self.duplicate_blocks_by_day.get(today, 0))
        snap["last_signal_source"] = self.last_signal_source
        snap["last_rejection_reason"] = self.last_rejection_reason
        snap["last_duplicate_block_reason"] = self.last_duplicate_block_reason
        snap["duplicate_cooldown_remaining_minutes"] = self.duplicate_cooldown_remaining_minutes
        snap["health_checks"] = self.last_health_checks
        snap["market_status"] = self.market_status
        snap["candle_fresh"] = bool(self.last_health_checks.get("candles_fresh", not self.stale_candles_detected))
        snap["stale_reason"] = self.stale_reason
        snap["warning_level"] = self.warning_level
        snap["paper_mode"] = settings.PAPER_TRADE_MODE
        snap["auto_trade"] = settings.ENABLE_AUTO_TRADE
        snap["forward_test_enabled"] = settings.FORWARD_TEST_ENABLED
        return snap

    def run_once(self) -> str:
        now_utc = datetime.utcnow()
        now_day = now_utc.strftime("%Y-%m-%d")
        self._daily_rollover_if_needed(now_day)

        self.market_status = self._infer_market_status(now_utc)

        candles = self.fetcher.fetch(settings.SYMBOL, settings.TIMEFRAME, settings.CANDLES_LOOKBACK)
        ok, msg = validate_candles(candles)
        if not ok:
            text = f"NO_TRADE | invalid data: {msg}"
            self.telegram.send(text)
            return text

        last_bar_time = datetime.utcfromtimestamp(int(candles.iloc[-1]["time"]))
        age_seconds = (datetime.utcnow() - last_bar_time).total_seconds()
        max_age = self._timeframe_seconds(settings.TIMEFRAME) + settings.STALE_CANDLE_BUFFER_SECONDS
        stale_candles = age_seconds > max_age
        self.stale_candles_detected = stale_candles
        if stale_candles:
            self.stale_candle_events_by_day[now_day] += 1
        if self.market_status == "CLOSED":
            self.market_closed_minutes_by_day[now_day] += (settings.CHECK_INTERVAL / 60.0)
        if self.market_status == "OPEN" and stale_candles:
            self.market_open_stale_events_by_day[now_day] += 1

        if not self.mt5.connected:
            self.stale_reason = "MT5 disconnected"
        elif self.market_status == "CLOSED":
            self.stale_reason = "Market closed"
        elif self.market_status == "OPEN" and stale_candles:
            self.stale_reason = "Data feed stale"
        else:
            self.stale_reason = "Unknown"

        self.warning_level = "info"
        if self.market_status == "OPEN" and stale_candles:
            self.warning_level = "critical"

        self.setup_store.mark_expired(datetime.utcnow())
        if settings.PAPER_TRADE_MODE:
            self.paper_executor.update_open_positions(candles)

        ctx = self.builder.build(settings.SYMBOL, settings.TIMEFRAME, candles)
        health = self._health_checks(
            stale_candles,
            float(ctx.spread_points) if ctx.spread_points is not None else None,
            self.market_status,
        )
        active_sources = route_sources(ctx)

        # Market-closed guard: no signal creation and no paper trade while closed.
        if self.market_status == "CLOSED":
            decision = FinalDecision(
                action="NO_TRADE",
                signal=None,
                reason="Market closed",
                debug=DecisionDebug(final_action="NO_TRADE", final_reason="Market closed"),
            )
            self.last_rejection_reason = "Market closed"
            today_metrics = self.paper_journal.get_today_metrics()
            stop_warnings = self._stop_warnings(today_metrics, stale_candles, False, self.market_status)
            critical_issue = any("Stale candles" in w or "Journal write" in w for w in stop_warnings)
            forward = self.paper_journal.get_forward_progress(
                critical_health_issue=critical_issue,
                minor_warning_count=len(stop_warnings),
                daily_loss_guard_triggers=len(self.daily_loss_guard_trigger_days),
                market_open_stale_events=sum(self.market_open_stale_events_by_day.values()),
            )
            live_summary = self._live_summary()
            live_summary["stop_warnings"] = stop_warnings
            live_summary["health_checks"] = health
            live_summary["forward_progress"] = forward
            text = status_card(ctx, decision, live_summary)
            self.telegram.send(text)
            if settings.PAPER_TRADE_MODE:
                self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
            return text

        candidates = []
        for setup in self.registry.active(active_sources):
            c = setup.check(ctx)
            if c is not None:
                candidates.append(c)
                if settings.PAPER_TRADE_MODE:
                    self.duplicate_guard.register_prepare(c, state=c.lifecycle_state)

        decision = self.decision_engine.decide(ctx, candidates, active_sources)

        if ctx.spread_points >= settings.SPREAD_ALERT_POINTS:
            if self.spread_high_since is None:
                self.spread_high_since = datetime.utcnow()
        else:
            self.spread_high_since = None

        spread_too_high_duration = False
        if self.spread_high_since is not None:
            spread_too_high_duration = (datetime.utcnow() - self.spread_high_since).total_seconds() >= (
                settings.SPREAD_HIGH_MAX_MINUTES * 60
            )

        today_metrics = self.paper_journal.get_today_metrics()
        if float(today_metrics.get("total_r", 0.0)) <= settings.FORWARD_TEST_MAX_DAILY_LOSS_R:
            self.daily_loss_guard_trigger_days.add(now_day)
        stop_warnings = self._stop_warnings(today_metrics, stale_candles, spread_too_high_duration, self.market_status)
        if stop_warnings:
            self.health_warnings_by_day[now_day] += 1
        critical_issue = any("Stale candles" in w or "Journal write" in w for w in stop_warnings)
        forward = self.paper_journal.get_forward_progress(
            critical_health_issue=critical_issue,
            minor_warning_count=len(stop_warnings),
            daily_loss_guard_triggers=len(self.daily_loss_guard_trigger_days),
            market_open_stale_events=sum(self.market_open_stale_events_by_day.values()),
        )

        if decision.action == "NO_TRADE":
            self.last_rejection_reason = decision.reason
            live_summary = self._live_summary()
            live_summary["stop_warnings"] = stop_warnings
            live_summary["health_checks"] = health
            live_summary["forward_progress"] = forward
            text = status_card(ctx, decision, live_summary)
            self.telegram.send(text)
            if settings.PAPER_TRADE_MODE:
                self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
            return text

        if decision.action == "ALERT_ONLY":
            self.last_rejection_reason = decision.reason
            text = prepare_card(decision.signal)
            self.telegram.send(text)
            if settings.PAPER_TRADE_MODE:
                self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
            return text

        if decision.signal is None:
            decision.reason = "Decision had no signal"
            decision.debug.final_reason = "Decision had no signal"
            decision.debug.final_action = decision.action
            self.last_rejection_reason = decision.reason
            live_summary = self._live_summary()
            live_summary["stop_warnings"] = stop_warnings
            live_summary["health_checks"] = health
            live_summary["forward_progress"] = forward
            text = status_card(ctx, decision, live_summary)
            self.telegram.send(text)
            if settings.PAPER_TRADE_MODE:
                self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
            return text

        if settings.PAPER_TRADE_MODE:
            if stale_candles:
                stale_reason = "Stale candles / data feed issue"
                self.last_rejection_reason = stale_reason
                decision.action = "NO_TRADE"
                decision.reason = stale_reason
                decision.debug.final_action = "NO_TRADE"
                decision.debug.final_reason = stale_reason
                live_summary = self._live_summary()
                live_summary["stop_warnings"] = stop_warnings
                live_summary["health_checks"] = health
                live_summary["forward_progress"] = forward
                text = status_card(ctx, decision, live_summary)
                self.telegram.send(text)
                self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
                return text

            tick = self.mt5.get_tick(settings.SYMBOL)
            next_price = float(tick.ask if decision.signal.direction == "BUY" else tick.bid)
            next_price_time = datetime.utcnow()

            is_duplicate, duplicate_reason, cooldown_remaining = self.duplicate_guard.should_block(decision.signal)
            if is_duplicate:
                self.duplicate_blocks_count += 1
                self.duplicate_blocks_by_day[now_day] += 1
                self.last_rejection_reason = duplicate_reason
                self.last_duplicate_block_reason = duplicate_reason
                self.duplicate_cooldown_remaining_minutes = cooldown_remaining
                try:
                    self.paper_executor.record_missed(
                        decision.signal,
                        ctx,
                        duplicate_reason,
                        active_sources,
                        next_price=next_price,
                        next_price_time=next_price_time,
                    )
                    self.journal_write_failed = False
                except Exception:
                    self.journal_write_failed = True
                decision.action = "NO_TRADE"
                decision.reason = duplicate_reason
                decision.debug.final_action = "NO_TRADE"
                decision.debug.final_reason = duplicate_reason
                live_summary = self._live_summary()
                live_summary["stop_warnings"] = stop_warnings
                live_summary["health_checks"] = health
                live_summary["forward_progress"] = forward
                text = status_card(ctx, decision, live_summary)
                self.telegram.send(text)
                self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
                return text

            self.duplicate_guard.register_prepare(decision.signal, state="ENTRY_SIGNAL")
            try:
                self.paper_executor.create_paper_position(
                    decision,
                    ctx,
                    active_sources,
                    next_price=next_price,
                    next_price_time=next_price_time,
                )
                self.journal_write_failed = False
            except Exception:
                self.journal_write_failed = True
            self.last_signal_source = decision.signal.source
            self.last_rejection_reason = "N/A"
            self.last_duplicate_block_reason = "N/A"
            self.duplicate_cooldown_remaining_minutes = 0

        text = signal_card(decision.signal, decision)
        self.telegram.send(text)

        if decision.action == "EXECUTE" and settings.ENABLE_AUTO_TRADE and not settings.PAPER_TRADE_MODE:
            self.executor.execute(decision.signal)

        if settings.PAPER_TRADE_MODE:
            self._safe_write_forward_summary(stop_warnings_count=len(stop_warnings))
        return text

    def run(self) -> None:
        while True:
            self.run_once()
            time.sleep(settings.CHECK_INTERVAL)
