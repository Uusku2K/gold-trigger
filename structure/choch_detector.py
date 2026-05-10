"""CHoCH detector."""

from __future__ import annotations

import pandas as pd


def detect_choch(df: pd.DataFrame) -> tuple[bool, bool]:
    if len(df) < 6:
        return False, False
    closes = df["close"].tail(6).tolist()
    up = closes[-1] > closes[-2] > closes[-3]
    down = closes[-1] < closes[-2] < closes[-3]
    return up, down
