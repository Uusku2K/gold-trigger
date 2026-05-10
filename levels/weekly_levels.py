"""Weekly levels."""

from __future__ import annotations

import pandas as pd


def weekly_levels(df: pd.DataFrame) -> tuple[float, float]:
    if df.empty:
        return 0.0, 0.0
    n = min(1200, len(df))
    w = df.tail(n)
    return float(w["high"].max()), float(w["low"].min())
