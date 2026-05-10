"""Swing detector."""

from __future__ import annotations

import pandas as pd


def last_swing(df: pd.DataFrame) -> tuple[float, float]:
    if len(df) < 30:
        return 0.0, 0.0
    w = df.tail(30)
    return float(w["high"].max()), float(w["low"].min())
