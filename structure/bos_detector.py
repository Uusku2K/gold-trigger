"""BOS detector."""

from __future__ import annotations

import pandas as pd


def detect_bos(df: pd.DataFrame) -> tuple[bool, bool]:
    if len(df) < 30:
        return False, False
    prev_high = float(df["high"].tail(30).iloc[:-1].max())
    prev_low = float(df["low"].tail(30).iloc[:-1].min())
    c = float(df["close"].iloc[-1])
    return c > prev_high, c < prev_low
