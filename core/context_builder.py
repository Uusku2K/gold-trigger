"""Context builder for one sniper brain."""

from __future__ import annotations

import pandas as pd

from core.context import MarketContext
from core.market_reader import MarketReader
from core.session_detector import session_from_timestamp
from core.spread_filter import spread_ok
from core.volatility_detector import volatility_ok, volatility_state
from data.mt5_client import MT5Client
from fibo.fibo_engine import FiboEngine
from fibo.fibo_zone import in_zone
from levels.asia_range import compute_asia_range
from levels.equal_high_low import detect_equal_high_low
from levels.london_range import compute_london_range
from levels.premium_discount import premium_discount_state
from levels.previous_day_levels import previous_day_levels
from levels.range_midline import midline
from levels.weekly_levels import weekly_levels
from liquidity.sweep_detector import detect_sweeps
from structure.bos_choch_detector import detect_bos_choch
from structure.breakout_detector import detect_breakout
from structure.swing_detector import last_swing
from structure.trend_detector import detect_trend
from triggers.trigger_engine import TriggerEngine


class ContextBuilder:
    def __init__(self, mt5: MT5Client) -> None:
        self.mt5 = mt5
        self.reader = MarketReader()
        self.fibo = FiboEngine()
        self.trigger_engine = TriggerEngine()

    def build(self, symbol: str, timeframe: str, candles: pd.DataFrame) -> MarketContext:
        tick = self.mt5.get_tick(symbol)
        price = float(candles["close"].iloc[-1])
        spread_points = (tick.ask - tick.bid) / 0.01

        ts = int(candles["time"].iloc[-1])
        session = session_from_timestamp(ts)

        tr = (candles["high"] - candles["low"]).tail(14)
        atr = float(tr.mean()) if not tr.empty else 0.0

        asia_high, asia_low = compute_asia_range(candles)
        london_high, london_low = compute_london_range(candles)
        pdh, pdl = previous_day_levels(candles)
        wh, wl = weekly_levels(candles)
        eqh, eql = detect_equal_high_low(candles)

        prior_window = candles.tail(61).iloc[:-1] if len(candles) > 61 else candles.iloc[:-1]
        if prior_window.empty:
            prior_window = candles
        range_high = float(prior_window["high"].max())
        range_low = float(prior_window["low"].min())
        rmid = midline(range_high, range_low)

        bos_choch = detect_bos_choch(candles)
        bo_up, bo_down, retest = detect_breakout(candles, range_high, range_low)

        sweeps = detect_sweeps(candles, asia_high, asia_low, pdh, pdl, eqh, eql)

        trend = detect_trend(candles)
        htf_bias = "BUY" if trend == "UP" else "SELL" if trend == "DOWN" else "UNKNOWN"

        swing_high, swing_low = last_swing(candles)
        fib = self.fibo.zones(swing_high, swing_low)

        use_shallow = bool(
            bo_up
            or bo_down
            or (atr > 5)
            or (trend in {"UP", "DOWN"} and not (sweeps["sweep_high"] or sweeps["sweep_low"]))
        )
        if use_shallow:
            fib_buy_low, fib_buy_high = fib["shallow_buy_low"], fib["shallow_buy_high"]
            fib_sell_low, fib_sell_high = fib["shallow_sell_low"], fib["shallow_sell_high"]
            fib_name = fib.get("shallow_name", "0.382-0.5")
        else:
            fib_buy_low, fib_buy_high = fib["buy_low"], fib["buy_high"]
            fib_sell_low, fib_sell_high = fib["sell_low"], fib["sell_high"]
            fib_name = fib.get("name", "0.5-0.786")

        fib_buy = in_zone(price, fib_buy_low, fib_buy_high)
        fib_sell = in_zone(price, fib_sell_low, fib_sell_high)

        bull_t, bear_t, tname = self.trigger_engine.detect(candles)
        zone_ok = fib_buy or fib_sell or sweeps["sweep_high"] or sweeps["sweep_low"] or retest or (premium_discount_state(price, range_high, range_low) != "NEUTRAL")
        if not zone_ok:
            bull_t = False
            bear_t = False
            tname = "NONE"

        ctx = MarketContext(
            symbol=symbol,
            timeframe=timeframe,
            session=session,
            market_state="UNKNOWN",
            price=price,
            spread_points=spread_points,
            volatility_state=volatility_state(atr),
            m15_bias=htf_bias,
            h1_bias=htf_bias,
            h4_bias=htf_bias,
            htf_bias=htf_bias,
            asia_high=asia_high,
            asia_low=asia_low,
            london_high=london_high,
            london_low=london_low,
            previous_day_high=pdh,
            previous_day_low=pdl,
            weekly_high=wh,
            weekly_low=wl,
            equal_high=eqh,
            equal_low=eql,
            range_high=range_high,
            range_low=range_low,
            range_midline=rmid,
            premium_discount_state=premium_discount_state(price, range_high, range_low),
            bos_up=bos_choch["bos_up"],
            bos_down=bos_choch["bos_down"],
            choch_up=bos_choch["choch_up"],
            choch_down=bos_choch["choch_down"],
            failed_choch_up=False,
            failed_choch_down=False,
            sweep_high=sweeps["sweep_high"],
            sweep_low=sweeps["sweep_low"],
            asia_high_sweep=sweeps["asia_high_sweep"],
            asia_low_sweep=sweeps["asia_low_sweep"],
            pdh_sweep=sweeps["pdh_sweep"],
            pdl_sweep=sweeps["pdl_sweep"],
            eqh_sweep=sweeps["eqh_sweep"],
            eql_sweep=sweeps["eql_sweep"],
            spike_up=(atr > 5 and price > rmid),
            spike_down=(atr > 5 and price < rmid),
            displacement_up=bo_up,
            displacement_down=bo_down,
            breakout_up=bo_up,
            breakout_down=bo_down,
            retest_hold=retest,
            fibo_buy_zone=fib_buy,
            fibo_sell_zone=fib_sell,
            fibo_level_name=fib_name,
            fibo_zone_low=fib_buy_low if fib_buy else fib_sell_low,
            fibo_zone_high=fib_buy_high if fib_buy else fib_sell_high,
            bullish_trigger=bull_t,
            bearish_trigger=bear_t,
            trigger_name=tname,
            atr=atr,
            spread_ok=spread_ok(spread_points),
            volatility_ok=volatility_ok(atr),
            news_risk=False,
            target_clear=True,
        )
        ctx.market_state = self.reader.detect_state(ctx)
        return ctx
