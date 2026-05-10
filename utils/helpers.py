"""
Utils - Helper functions and utilities
"""

import logging
from datetime import datetime, timezone
from typing import List, Tuple

logger = logging.getLogger(__name__)

class TimeUtils:
    """Time utility functions"""
    
    @staticmethod
    def get_current_time_utc() -> datetime:
        """Get current UTC time"""
        return datetime.now(timezone.utc)
    
    @staticmethod
    def get_session(hour: int) -> str:
        """Determine trading session by hour"""
        if 22 <= hour or hour < 8:
            return "ASIA"
        elif 8 <= hour < 16:
            return "LONDON"
        elif 16 <= hour < 21:
            return "NY"
        else:
            return "UNKNOWN"


class PriceUtils:
    """Price utility functions"""
    
    @staticmethod
    def pips_to_price(pips: float, symbol: str = "XAUUSD") -> float:
        """Convert pips to price value"""
        # For GOLD, 1 pip = 0.10
        if "XAU" in symbol:
            return pips * 0.10
        # For most forex, 1 pip = 0.0001
        return pips * 0.0001
    
    @staticmethod
    def price_to_pips(price_diff: float, symbol: str = "XAUUSD") -> float:
        """Convert price difference to pips"""
        if "XAU" in symbol:
            return price_diff / 0.10
        return price_diff / 0.0001
    
    @staticmethod
    def round_to_nearest_level(price: float, level_step: float = 5) -> float:
        """Round price to nearest level (useful for liquidity levels)"""
        return round(price / level_step) * level_step


class MathUtils:
    """Math utility functions"""
    
    @staticmethod
    def calculate_percentage(value: float, percentage: float) -> float:
        """Calculate percentage of a value"""
        return (value * percentage) / 100
    
    @staticmethod
    def calculate_ratio(num1: float, num2: float) -> float:
        """Calculate ratio between two numbers"""
        if num2 == 0:
            return 0
        return num1 / num2
    
    @staticmethod
    def find_highest(values: List[float]) -> Tuple[float, int]:
        """Find highest value and its index"""
        if not values:
            return None, -1
        max_val = max(values)
        return max_val, values.index(max_val)
    
    @staticmethod
    def find_lowest(values: List[float]) -> Tuple[float, int]:
        """Find lowest value and its index"""
        if not values:
            return None, -1
        min_val = min(values)
        return min_val, values.index(min_val)


class Logger:
    """Logging utility"""
    
    @staticmethod
    def setup_logger(name: str, log_file: str) -> logging.Logger:
        """Setup a logger instance"""
        logger = logging.getLogger(name)
        
        if not logger.handlers:
            handler = logging.FileHandler(log_file)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
