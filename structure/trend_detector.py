"""Trend detector."""

from __future__ import annotations

import pandas as pd


def detect_trend(df: pd.DataFrame) -> str:
    if len(df) < 50:
        return "UNKNOWN"
    a = float(df["close"].tail(20).mean())
    b = float(df["close"].tail(50).mean())
    if a > b:
        return "UP"
    if a < b:
        return "DOWN"
    return "RANGE"
