"""Trigger engine with guarded trigger validation zones."""

from __future__ import annotations

import pandas as pd


class TriggerEngine:
    def detect(self, df: pd.DataFrame) -> tuple[bool, bool, str]:
        if len(df) < 3:
            return False, False, "NONE"
        a = df.iloc[-1]
        b = df.iloc[-2]

        bullish_engulf = a["close"] > a["open"] and b["close"] < b["open"] and a["close"] >= b["open"] and a["open"] <= b["close"]
        bearish_engulf = a["close"] < a["open"] and b["close"] > b["open"] and a["open"] >= b["close"] and a["close"] <= b["open"]

        bullish_wick = (min(a["open"], a["close"]) - a["low"]) > abs(a["close"] - a["open"]) * 1.2
        bearish_wick = (a["high"] - max(a["open"], a["close"])) > abs(a["close"] - a["open"]) * 1.2

        strong_bull = a["close"] > a["open"] and a["close"] > b["high"]
        strong_bear = a["close"] < a["open"] and a["close"] < b["low"]

        micro_high_break = a["high"] > max(df["high"].tail(3).iloc[:-1])
        micro_low_break = a["low"] < min(df["low"].tail(3).iloc[:-1])

        if bullish_engulf or bullish_wick or strong_bull or micro_high_break:
            return True, False, "BULLISH_TRIGGER"
        if bearish_engulf or bearish_wick or strong_bear or micro_low_break:
            return False, True, "BEARISH_TRIGGER"
        return False, False, "NONE"
