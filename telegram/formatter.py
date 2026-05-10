"""Telegram format helpers."""

from __future__ import annotations

from datetime import datetime

from typing import Optional

from config import settings
from core.context import MarketContext
from strategy.models import FinalDecision, SignalCandidate


def _fmt_price(value: float) -> str:
    return f"{value:.2f}"


def _fmt_pct(value: int) -> str:
    return f"{value}%"


def _extract_aligned_sources(signal: SignalCandidate) -> list[str]:
    for reason in signal.reasons:
        if "sources aligned:" in reason:
            right = reason.split("sources aligned:", 1)[1].strip()
            if not right:
                return [signal.source]
            return [s.strip() for s in right.split(",") if s.strip()]
    return [signal.source]


def status_card(ctx: MarketContext, decision: FinalDecision, live_summary: Optional[dict] = None) -> str:
    dbg = decision.debug
    conflict_text = "YES" if dbg.conflict_detected else "NO"
    risk_result = "PASS" if dbg.risk_passed else "FAIL" if dbg.risk_checked else "N/A"
    live_block = ""
    if live_summary:
        health_checks = live_summary.get("health_checks", {})
        health_bad = [k for k, v in health_checks.items() if not v]
        stop_warnings = live_summary.get("stop_warnings", [])
        fwd = live_summary.get("forward_progress", {})
        best_day = fwd.get("best_day", {"date": "N/A", "total_r": 0.0})
        worst_day = fwd.get("worst_day", {"date": "N/A", "total_r": 0.0})
        verdict = fwd.get("forward_target_status", "WATCH")
        live_block = (
            "\n"
            "📊 FORWARD TEST STATUS\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            f"Paper Mode: {'ON' if live_summary.get('paper_mode', False) else 'OFF'}\n"
            f"Auto Trade: {'ON' if live_summary.get('auto_trade', False) else 'OFF'}\n"
            f"Forward Verdict: {verdict}\n"
            f"Forward Days: {fwd.get('forward_test_day_count', 0)}\n"
            f"Paper Trades: {fwd.get('total_paper_trades', 0)}\n"
            f"Avg Trades/Day: {fwd.get('avg_trades_per_day', 0.0)}\n"
            f"Current PF: {fwd.get('current_pf', 0.0)}\n"
            f"Total R: {fwd.get('total_r', 0.0)}\n"
            f"Today Signals: {live_summary.get('today_signals', 0)}\n"
            f"Today W/L: {live_summary.get('today_wins', 0)}/{live_summary.get('today_losses', 0)}\n"
            f"Today PnL: {live_summary.get('today_total_r', 0.0):.2f} R\n"
            f"Open Paper Trades: {live_summary.get('open_paper_trades', 0)}\n"
            f"Duplicate Blocks Today: {live_summary.get('duplicate_blocks_today', 0)}\n"
            f"Last Duplicate Reason: {live_summary.get('last_duplicate_block_reason', 'N/A')}\n"
            f"Market Status: {live_summary.get('market_status', 'UNKNOWN')}\n"
            f"Candle Fresh: {live_summary.get('candle_fresh', False)}\n"
            f"Stale Reason: {live_summary.get('stale_reason', 'Unknown')}\n"
            f"Warning Level: {live_summary.get('warning_level', 'info')}\n"
            f"Last Signal: {live_summary.get('last_signal_source', 'N/A')}\n"
            f"Last Rejection: {live_summary.get('last_rejection_reason', 'N/A')}\n"
            f"Cooldown Remaining (m): {live_summary.get('duplicate_cooldown_remaining_minutes', 0)}\n"
            f"Health: {'OK' if not health_bad else 'WARN'}"
            f"{'' if not health_bad else ' (' + ', '.join(health_bad) + ')'}\n"
            f"Stop Warnings Count: {fwd.get('stop_warnings_count', 0)}\n"
            f"Best Day: {best_day.get('date', 'N/A')} ({best_day.get('total_r', 0.0)})\n"
            f"Worst Day: {worst_day.get('date', 'N/A')} ({worst_day.get('total_r', 0.0)})\n"
            f"Stop Warnings: {'none' if not stop_warnings else '; '.join(stop_warnings)}\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
        )

    return (
        f"📡 MARKET STATUS · {ctx.symbol}\n"
        "══════════════════════════════════\n"
        f"🕒 Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC\n"
        f"🌍 Session: {ctx.session}\n"
        f"📊 Market: {ctx.market_state}\n"
        f"🌡 Volatility: {ctx.volatility_state} | ATR: {_fmt_price(ctx.atr)}\n"
        f"📏 Spread: {_fmt_price(ctx.spread_points)} | SpreadOK: {ctx.spread_ok}\n"
        f"🧭 HTF Bias: {ctx.htf_bias}\n"
        f"💧 Sweeps: high={ctx.sweep_high}, low={ctx.sweep_low}\n"
        f"🧱 BOS/CHoCH: {ctx.bos_up}/{ctx.bos_down}/{ctx.choch_up}/{ctx.choch_down}\n"
        f"📐 Fibo Zone: buy={ctx.fibo_buy_zone}, sell={ctx.fibo_sell_zone}\n"
        f"🕯 Trigger: {ctx.trigger_name}\n"
        "\n"
        "🧠 DECISION DEBUG\n"
        f"Active Sources: {', '.join(dbg.active_sources)}\n"
        f"Candidates Found: {dbg.candidate_count}\n"
        f"BUY Candidates: {dbg.buy_candidate_count}\n"
        f"SELL Candidates: {dbg.sell_candidate_count}\n"
        f"Conflict: {conflict_text} ({dbg.conflict_reason or 'none'})\n"
        f"Risk Checked: {dbg.risk_checked}\n"
        f"Risk Result: {risk_result}"
        f"{f' ({dbg.risk_rejection_reason})' if dbg.risk_rejection_reason else ''}\n"
        f"Final Action: {dbg.final_action}\n"
        f"Reason: {dbg.final_reason or decision.reason}\n"
        f"{live_block}"
        "══════════════════════════════════"
    )


def prepare_card(signal: SignalCandidate) -> str:
    aligned = _extract_aligned_sources(signal)

    return (
        "🟡 PREPARE SETUP\n"
        "══════════════════════════════════\n"
        f"Source: {signal.source}\n"
        f"Direction: {signal.direction}\n"
        f"Grade: {signal.grade} | Score: {signal.score} | Confidence: {_fmt_pct(signal.confidence)}\n"
        f"Entry: {_fmt_price(signal.entry)}\n"
        f"SL: {_fmt_price(signal.sl)}\n"
        f"TP1: {_fmt_price(signal.tp1)}\n"
        f"RR: {signal.rr:.2f}\n"
        f"Aligned: {', '.join(aligned)}\n"
        f"Reason: {'; '.join(signal.reasons)}\n"
        "══════════════════════════════════"
    )


def signal_card(signal: SignalCandidate, decision: FinalDecision) -> str:
    direction_icon = "🟢" if signal.direction == "BUY" else "🔴"
    structure = signal.direction.title()
    trend = "N/A"
    momentum = "N/A"
    pattern = "N/A"
    if signal.setup_tags:
        pattern = ", ".join(signal.setup_tags)

    # Derive lightweight debug hints from free-text reasons without touching strategy logic.
    reason_blob = " ".join(signal.reasons).lower()
    if any(k in reason_blob for k in ["bos up", "choch up", "bullish", "up bias"]):
        trend = "UP"
        momentum = "BULLISH"
    elif any(k in reason_blob for k in ["bos down", "choch down", "bearish", "down bias"]):
        trend = "DOWN"
        momentum = "BEARISH"

    if "fakeout" in reason_blob:
        structure = "FAKEOUT"
    elif "sweep" in reason_blob:
        structure = "SWEEP"
    elif "breakout" in reason_blob:
        structure = "BREAKOUT"

    risk_value = abs(signal.entry - signal.sl) * signal.lot_size

    return (
        f"{direction_icon} {signal.direction} SIGNAL\n"
        f"{settings.SYMBOL}  {settings.TIMEFRAME}\n"
        f"{signal.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
        "\n"
        f"Price:       {_fmt_price(signal.entry)}\n"
        f"Confidence:  {_fmt_pct(signal.confidence)}\n"
        "\n"
        "= SETUP =\n"
        f"Type: {signal.source}\n"
        f"Structure: {structure}\n"
        f"Trend: {trend}\n"
        f"Momentum: {momentum}\n"
        f"Pattern: {pattern}\n"
        "\n"
        "= ENTRY =\n"
        f"Entry: {_fmt_price(signal.entry)}\n"
        f"SL:    {_fmt_price(signal.sl)}\n"
        f"TP1:   {_fmt_price(signal.tp1)}\n"
        f"TP2:   {_fmt_price(signal.tp2)}\n"
        f"TP3:   {_fmt_price(signal.tp3)}\n"
        "\n"
        "= TARGETS =\n"
        f"RR:         {signal.rr:.2f}\n"
        f"Score:      {signal.score}\n"
        f"Lot:        {signal.lot_size:.2f}\n"
        f"Risk:       {risk_value:.2f}\n"
        "\n"
        "-- REASON --\n"
        f"{' ; '.join(signal.reasons)}\n"
        "\n"
        "FIBO DEBUG\n"
        f"Trend: {trend}\n"
        f"Decision: {signal.direction}\n"
        f"Reason: {decision.reason}\n"
        f"Confidence: {_fmt_pct(signal.confidence)}"
    )
