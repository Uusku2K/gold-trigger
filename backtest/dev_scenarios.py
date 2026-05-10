"""Local synthetic decision scenarios for Phase 1 validation/debug."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.context import MarketContext
from risk.risk_manager import RiskManager
from setups.setup_registry import SetupRegistry
from strategy.decision_engine import DecisionEngine
from strategy.source_router import route_sources
from telegram.formatter import prepare_card, signal_card, status_card


def _base_context() -> MarketContext:
    return MarketContext(
        symbol="XAUUSD",
        timeframe="M1",
        session="LONDON",
        market_state="RANGE",
        price=2300.0,
        spread_points=12.0,
        volatility_state="NORMAL",
        htf_bias="BUY",
        asia_high=2305.0,
        asia_low=2295.0,
        london_high=2310.0,
        london_low=2290.0,
        previous_day_high=2315.0,
        previous_day_low=2288.0,
        weekly_high=2330.0,
        weekly_low=2275.0,
        equal_high=2306.0,
        equal_low=2294.0,
        range_high=2304.0,
        range_low=2296.0,
        range_midline=2300.0,
        premium_discount_state="DISCOUNT",
        bos_up=False,
        bos_down=False,
        choch_up=False,
        choch_down=False,
        failed_choch_up=False,
        failed_choch_down=False,
        sweep_high=False,
        sweep_low=False,
        asia_high_sweep=False,
        asia_low_sweep=False,
        pdh_sweep=False,
        pdl_sweep=False,
        eqh_sweep=False,
        eql_sweep=False,
        spike_up=False,
        spike_down=False,
        displacement_up=False,
        displacement_down=False,
        breakout_up=False,
        breakout_down=False,
        retest_hold=False,
        fibo_buy_zone=False,
        fibo_sell_zone=False,
        fibo_level_name="NONE",
        fibo_zone_low=0.0,
        fibo_zone_high=0.0,
        bullish_trigger=False,
        bearish_trigger=False,
        trigger_name="NONE",
        atr=1.6,
        spread_ok=True,
        volatility_ok=True,
        news_risk=False,
        target_clear=True,
    )


def synthetic_range_no_signal() -> MarketContext:
    ctx = _base_context()
    ctx.market_state = "RANGE"
    return ctx


def synthetic_asia_low_sweep_buy() -> MarketContext:
    ctx = _base_context()
    ctx.market_state = "RANGE"
    ctx.asia_low_sweep = True
    ctx.sweep_low = True
    ctx.choch_up = True
    ctx.fibo_buy_zone = True
    ctx.bullish_trigger = True
    ctx.trigger_name = "BULLISH_TRIGGER"
    ctx.premium_discount_state = "DISCOUNT"
    ctx.htf_bias = "BUY"
    return ctx


def synthetic_asia_high_sweep_sell() -> MarketContext:
    ctx = _base_context()
    ctx.market_state = "RANGE"
    ctx.price = 2302.0
    ctx.asia_high_sweep = True
    ctx.sweep_high = True
    ctx.choch_down = True
    ctx.fibo_sell_zone = True
    ctx.bearish_trigger = True
    ctx.trigger_name = "BEARISH_TRIGGER"
    ctx.premium_discount_state = "PREMIUM"
    ctx.htf_bias = "SELL"
    return ctx


def synthetic_conflict_buy_sell() -> MarketContext:
    ctx = _base_context()
    ctx.market_state = "RANGE"
    ctx.breakout_up = True
    ctx.breakout_down = True
    ctx.bos_up = True
    ctx.bos_down = True
    ctx.fibo_buy_zone = True
    ctx.fibo_sell_zone = True
    ctx.bullish_trigger = True
    ctx.bearish_trigger = True
    ctx.trigger_name = "DUAL_TRIGGER"
    return ctx


def synthetic_breakout_pullback_buy() -> MarketContext:
    ctx = _base_context()
    ctx.market_state = "BREAKOUT_UP"
    ctx.breakout_up = True
    ctx.bos_up = True
    ctx.fibo_buy_zone = True
    ctx.bullish_trigger = True
    ctx.trigger_name = "BULLISH_TRIGGER"
    ctx.htf_bias = "BUY"
    return ctx


def _run_single(name: str, ctx: MarketContext) -> None:
    registry = SetupRegistry()
    decision_engine = DecisionEngine(RiskManager())

    active_sources = route_sources(ctx)
    candidates = []
    for setup in registry.active(active_sources):
        candidate = setup.check(ctx)
        if candidate is not None:
            candidates.append(candidate)

    decision = decision_engine.decide(ctx, candidates, active_sources)

    print("=" * 72)
    print(f"SCENARIO: {name}")
    print(f"ACTION: {decision.action} | REASON: {decision.reason}")

    if decision.action == "NO_TRADE" or decision.signal is None:
        print(status_card(ctx, decision))
    elif decision.action == "ALERT_ONLY":
        print(prepare_card(decision.signal))
    else:
        print(signal_card(decision.signal, decision))


SCENARIOS = {
    "synthetic_range_no_signal": synthetic_range_no_signal,
    "synthetic_asia_low_sweep_buy": synthetic_asia_low_sweep_buy,
    "synthetic_asia_high_sweep_sell": synthetic_asia_high_sweep_sell,
    "synthetic_conflict_buy_sell": synthetic_conflict_buy_sell,
    "synthetic_breakout_pullback_buy": synthetic_breakout_pullback_buy,
}


def run_scenarios(single_name: str = "") -> None:
    if single_name:
        factory = SCENARIOS.get(single_name)
        if factory is None:
            raise ValueError(f"Unknown scenario: {single_name}")
        _run_single(single_name, factory())
        return

    for name, factory in SCENARIOS.items():
        _run_single(name, factory())


if __name__ == "__main__":
    run_scenarios()
