"""Basic candle validation."""

from __future__ import annotations

import pandas as pd


def validate_candles(df: pd.DataFrame, min_rows: int = 50) -> tuple[bool, str]:
    required = {"time", "open", "high", "low", "close"}
    if df is None or df.empty:
        return False, "No candle data"
    if not required.issubset(set(df.columns)):
        return False, "Missing required candle fields"
    if len(df) < min_rows:
        return False, f"Not enough candles: {len(df)}"
    if (df["high"] < df["low"]).any():
        return False, "Invalid OHLC values"
    return True, "ok"
