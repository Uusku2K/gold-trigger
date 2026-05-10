"""Breakout detector."""

from __future__ import annotations

import pandas as pd


def detect_breakout(df: pd.DataFrame, range_high: float, range_low: float) -> tuple[bool, bool, bool]:
    if df.empty:
        return False, False, False
    close = float(df["close"].iloc[-1])
    up = close > range_high
    down = close < range_low
    retest = range_low <= close <= range_high
    return up, down, retest
