"""Forward-test verdict evaluation helpers."""

from __future__ import annotations

from typing import Dict, List


def evaluate_forward_verdict(
    day_count: int,
    avg_trades_per_day: float,
    profit_factor: float,
    total_r: float,
    critical_health_issue: bool,
    minor_warning_count: int,
    daily_loss_guard_triggers: int,
    min_trades_per_day: float,
    max_trades_per_day: float,
    min_pf: float,
    min_days: int,
    market_open_stale_events: int,
) -> Dict:
    reasons: List[str] = []

    if profit_factor < 1.0 and day_count >= min_days:
        reasons.append("PF < 1.0")
    if total_r < 0 and day_count >= min_days:
        reasons.append("Total R < 0")
    if critical_health_issue:
        reasons.append("Critical health issue persists")
    if daily_loss_guard_triggers >= 2:
        reasons.append("Daily loss guard repeatedly triggered")
    if market_open_stale_events >= 3:
        reasons.append("Market-open stale candle events repeatedly happened")

    if reasons:
        return {"verdict": "FAIL", "reasons": reasons}

    if day_count < min_days:
        return {
            "verdict": "WATCH",
            "reasons": [f"Insufficient forward sample ({day_count}/{min_days} days)"],
        }

    in_trade_band = min_trades_per_day <= avg_trades_per_day <= max_trades_per_day
    pass_conditions = [
        in_trade_band,
        profit_factor >= min_pf,
        total_r > 0,
        not critical_health_issue,
    ]

    if all(pass_conditions) and minor_warning_count == 0:
        return {"verdict": "PASS", "reasons": ["Forward targets satisfied"]}

    watch_reasons: List[str] = []
    if profit_factor > 0 and profit_factor < min_pf:
        watch_reasons.append(f"PF below target ({profit_factor:.2f} < {min_pf:.2f})")
    if avg_trades_per_day < min_trades_per_day:
        watch_reasons.append("Trades/day below target")
    if avg_trades_per_day > max_trades_per_day:
        watch_reasons.append("Trades/day above target")
    if minor_warning_count > 0:
        watch_reasons.append("Minor warnings present")

    if not watch_reasons:
        watch_reasons.append("Forward criteria not fully satisfied yet")

    return {"verdict": "WATCH", "reasons": watch_reasons}
