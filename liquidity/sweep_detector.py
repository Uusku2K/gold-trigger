"""Liquidity sweep detector."""

from __future__ import annotations

import pandas as pd


def detect_sweeps(df: pd.DataFrame, asia_high: float, asia_low: float, pdh: float, pdl: float, eqh: float, eql: float) -> dict:
    if len(df) < 2:
        return {k: False for k in ["sweep_high","sweep_low","asia_high_sweep","asia_low_sweep","pdh_sweep","pdl_sweep","eqh_sweep","eql_sweep"]}
    last = df.iloc[-1]
    prev_close = float(df["close"].iloc[-2])
    high = float(last["high"])
    low = float(last["low"])
    close = float(last["close"])

    asia_high_sweep = high > asia_high and close < asia_high if asia_high else False
    asia_low_sweep = low < asia_low and close > asia_low if asia_low else False
    pdh_sweep = high > pdh and close < pdh if pdh else False
    pdl_sweep = low < pdl and close > pdl if pdl else False
    eqh_sweep = high > eqh and close < eqh if eqh else False
    eql_sweep = low < eql and close > eql if eql else False

    return {
        "sweep_high": any([asia_high_sweep, pdh_sweep, eqh_sweep]),
        "sweep_low": any([asia_low_sweep, pdl_sweep, eql_sweep]),
        "asia_high_sweep": asia_high_sweep,
        "asia_low_sweep": asia_low_sweep,
        "pdh_sweep": pdh_sweep,
        "pdl_sweep": pdl_sweep,
        "eqh_sweep": eqh_sweep,
        "eql_sweep": eql_sweep,
    }
