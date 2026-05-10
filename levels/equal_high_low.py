"""Equal high/low detector."""

from __future__ import annotations

import pandas as pd


def detect_equal_high_low(df: pd.DataFrame, tol: float = 0.2) -> tuple[float, float]:
    if len(df) < 10:
        return 0.0, 0.0
    highs = df["high"].tail(20).round(1)
    lows = df["low"].tail(20).round(1)
    eqh = float(highs.mode().iloc[0]) if not highs.mode().empty else 0.0
    eql = float(lows.mode().iloc[0]) if not lows.mode().empty else 0.0
    return eqh, eql
