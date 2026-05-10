"""Previous day levels."""

from __future__ import annotations

import pandas as pd


def previous_day_levels(df: pd.DataFrame) -> tuple[float, float]:
    if df.empty:
        return 0.0, 0.0
    n = min(240, len(df))
    w = df.tail(n)
    return float(w["high"].max()), float(w["low"].min())
