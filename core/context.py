"""Market context model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MarketContext:
    symbol: str
    timeframe: str
    session: str
    market_state: str
    price: float
    spread_points: float
    volatility_state: str
    m15_bias: str = "UNKNOWN"
    h1_bias: str = "UNKNOWN"
    h4_bias: str = "UNKNOWN"
    htf_bias: str = "UNKNOWN"
    asia_high: float = 0.0
    asia_low: float = 0.0
    london_high: float = 0.0
    london_low: float = 0.0
    previous_day_high: float = 0.0
    previous_day_low: float = 0.0
    weekly_high: float = 0.0
    weekly_low: float = 0.0
    equal_high: float = 0.0
    equal_low: float = 0.0
    range_high: float = 0.0
    range_low: float = 0.0
    range_midline: float = 0.0
    premium_discount_state: str = "NEUTRAL"
    bos_up: bool = False
    bos_down: bool = False
    choch_up: bool = False
    choch_down: bool = False
    failed_choch_up: bool = False
    failed_choch_down: bool = False
    sweep_high: bool = False
    sweep_low: bool = False
    asia_high_sweep: bool = False
    asia_low_sweep: bool = False
    pdh_sweep: bool = False
    pdl_sweep: bool = False
    eqh_sweep: bool = False
    eql_sweep: bool = False
    spike_up: bool = False
    spike_down: bool = False
    displacement_up: bool = False
    displacement_down: bool = False
    breakout_up: bool = False
    breakout_down: bool = False
    retest_hold: bool = False
    fibo_buy_zone: bool = False
    fibo_sell_zone: bool = False
    fibo_level_name: str = "NONE"
    fibo_zone_low: float = 0.0
    fibo_zone_high: float = 0.0
    bullish_trigger: bool = False
    bearish_trigger: bool = False
    trigger_name: str = "NONE"
    atr: float = 0.0
    spread_ok: bool = False
    volatility_ok: bool = False
    news_risk: bool = False
    target_clear: bool = False
