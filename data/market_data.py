"""
Market Data - Fetch and manage market data
"""

import logging
from typing import List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class MarketDataFetcher:
    """Fetch market data from MT5 or data providers"""
    
    def __init__(self, symbol: str = "XAUUSD"):
        self.symbol = symbol
        self.candles = []
        self.last_update = None
        
        logger.info(f"MarketDataFetcher initialized for {symbol}")
    
    def fetch_candles(self, timeframe: int = 5, count: int = 200) -> List:
        """
        Fetch candles from MT5
        
        Args:
            timeframe: Timeframe in minutes (1, 5, 15, 60, etc.)
            count: Number of candles to fetch
            
        Returns:
            List of candle data
        """
        try:
            # TODO: Implement MT5 candle fetching
            # import MetaTrader5 as mt5
            # rates = mt5.copy_rates_from_pos(symbol, timeframe_to_mt5(timeframe), 0, count)
            
            logger.info(f"Fetched {count} candles for {self.symbol} {timeframe}m")
            self.last_update = datetime.now()
            
            return self.candles
            
        except Exception as e:
            logger.error(f"Failed to fetch candles: {str(e)}")
            return []
    
    def get_latest_candle(self):
        """Get the latest candle"""
        return self.candles[-1] if self.candles else None
    
    def get_candle_range(self, start_idx: int, end_idx: int) -> List:
        """Get candles in range"""
        return self.candles[start_idx:end_idx]
    
    def update_candles(self, new_candles: List):
        """Update candles"""
        self.candles = new_candles
        self.last_update = datetime.now()
        logger.debug(f"Candles updated: {len(new_candles)} candles")
