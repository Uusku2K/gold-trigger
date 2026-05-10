"""MetaTrader 5 client with safe fallback mock mode."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from config import settings


@dataclass
class Tick:
    bid: float
    ask: float


class MT5Client:
    def __init__(self) -> None:
        self.connected = False
        self._mt5: Any = None

    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5  # type: ignore

            ok = mt5.initialize(login=int(settings.MT5_LOGIN) if settings.MT5_LOGIN else None,
                                password=settings.MT5_PASSWORD or None,
                                server=settings.MT5_SERVER or None)
            self.connected = bool(ok)
            self._mt5 = mt5 if ok else None
            return self.connected
        except Exception:
            self.connected = False
            self._mt5 = None
            return False

    def shutdown(self) -> None:
        if self._mt5:
            self._mt5.shutdown()

    def get_tick(self, symbol: str) -> Tick:
        if self._mt5:
            t = self._mt5.symbol_info_tick(symbol)
            if t:
                return Tick(bid=float(t.bid), ask=float(t.ask))
        # fallback mock spread
        return Tick(bid=2300.00, ask=2300.20)

    def copy_rates(self, symbol: str, timeframe: str, count: int) -> list[dict]:
        if not self._mt5:
            return []
        self._mt5.symbol_select(symbol, True)
        tf_map = {
            "M1": self._mt5.TIMEFRAME_M1,
            "M5": self._mt5.TIMEFRAME_M5,
            "M15": self._mt5.TIMEFRAME_M15,
            "H1": self._mt5.TIMEFRAME_H1,
            "H4": self._mt5.TIMEFRAME_H4,
        }
        tf = tf_map.get(timeframe, self._mt5.TIMEFRAME_M1)
        rates = self._mt5.copy_rates_from_pos(symbol, tf, 0, count)
        if rates is None:
            return []
        return self._normalize_rates(rates)

    def copy_rates_range(self, symbol: str, timeframe: str, date_from: datetime, date_to: datetime) -> list[dict]:
        if not self._mt5:
            return []
        self._mt5.symbol_select(symbol, True)
        tf_map = {
            "M1": self._mt5.TIMEFRAME_M1,
            "M5": self._mt5.TIMEFRAME_M5,
            "M15": self._mt5.TIMEFRAME_M15,
            "H1": self._mt5.TIMEFRAME_H1,
            "H4": self._mt5.TIMEFRAME_H4,
        }
        tf = tf_map.get(timeframe, self._mt5.TIMEFRAME_M1)
        rates = self._mt5.copy_rates_range(symbol, tf, date_from, date_to)
        if rates is None:
            return []
        return self._normalize_rates(rates)

    def copy_rates_last(self, symbol: str, timeframe: str, total_count: int, chunk_size: int = 50000) -> list[dict]:
        if not self._mt5:
            return []
        self._mt5.symbol_select(symbol, True)

        tf_map = {
            "M1": self._mt5.TIMEFRAME_M1,
            "M5": self._mt5.TIMEFRAME_M5,
            "M15": self._mt5.TIMEFRAME_M15,
            "H1": self._mt5.TIMEFRAME_H1,
            "H4": self._mt5.TIMEFRAME_H4,
        }
        tf = tf_map.get(timeframe, self._mt5.TIMEFRAME_M1)

        out: list[dict] = []
        remaining = max(0, total_count)
        pos = 0

        while remaining > 0:
            pull = min(chunk_size, remaining)
            rates = self._mt5.copy_rates_from_pos(symbol, tf, pos, pull)
            if rates is None or len(rates) == 0:
                break
            out.extend(self._normalize_rates(rates))
            got = len(rates)
            pos += got
            remaining -= got
            if got < pull:
                break

        # Deduplicate and keep chronological order.
        if not out:
            return []
        uniq = {row["time"]: row for row in out}
        return [uniq[t] for t in sorted(uniq.keys())]

    def _normalize_rates(self, rates: Any) -> list[dict]:
        out: list[dict] = []
        for r in rates:
            out.append({
                "time": int(r["time"]),
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
                "tick_volume": int(r["tick_volume"]),
            })
        return out
