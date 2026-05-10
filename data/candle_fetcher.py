"""Candles fetching with fallback synthetic data."""

from __future__ import annotations

from datetime import datetime, timedelta
import random

import pandas as pd

from data.mt5_client import MT5Client


class CandleFetcher:
    def __init__(self, client: MT5Client) -> None:
        self.client = client

    def fetch(self, symbol: str, timeframe: str, lookback: int) -> pd.DataFrame:
        rows = self.client.copy_rates(symbol, timeframe, lookback)
        if rows:
            return pd.DataFrame(rows)
        # synthetic fallback for runnable development mode
        now = datetime.utcnow()
        price = 2300.0
        data: list[dict] = []
        for i in range(lookback):
            ts = int((now - timedelta(minutes=lookback - i)).timestamp())
            move = random.uniform(-1.2, 1.2)
            o = price
            c = price + move
            h = max(o, c) + random.uniform(0.0, 0.8)
            l = min(o, c) - random.uniform(0.0, 0.8)
            data.append({"time": ts, "open": o, "high": h, "low": l, "close": c, "tick_volume": 100})
            price = c
        return pd.DataFrame(data)
