"""Asia range utilities."""

from __future__ import annotations

import pandas as pd


def compute_asia_range(df: pd.DataFrame) -> tuple[float, float]:
    if df.empty:
        return 0.0, 0.0
    n = min(120, len(df))
    w = df.tail(n)
    return float(w["high"].max()), float(w["low"].min())
