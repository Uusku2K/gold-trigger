"""Fibonacci engine and zones."""

from __future__ import annotations


class FiboEngine:
    def zones(self, swing_high: float, swing_low: float) -> dict:
        if swing_high <= swing_low:
            return {
                "buy_low": 0.0,
                "buy_high": 0.0,
                "sell_low": 0.0,
                "sell_high": 0.0,
                "shallow_buy_low": 0.0,
                "shallow_buy_high": 0.0,
                "shallow_sell_low": 0.0,
                "shallow_sell_high": 0.0,
                "name": "NONE",
            }
        rng = swing_high - swing_low
        z50 = swing_high - rng * 0.5
        z786 = swing_high - rng * 0.786
        z382 = swing_high - rng * 0.382
        return {
            "buy_low": min(z786, z50),
            "buy_high": max(z786, z50),
            "sell_low": min(z786, z50),
            "sell_high": max(z786, z50),
            "shallow_buy_low": min(z50, z382),
            "shallow_buy_high": max(z50, z382),
            "shallow_sell_low": min(z50, z382),
            "shallow_sell_high": max(z50, z382),
            "name": "0.5-0.786",
            "shallow_name": "0.382-0.5",
            "tp2_ext": swing_high + rng * 0.272,
            "tp3_ext": swing_high + rng * 0.618,
        }
