"""
Filters - Entry/Exit filters for signal quality
"""

import logging
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)

class FilterEngine:
    """Manage trading filters"""
    
    def __init__(self):
        logger.info("FilterEngine initialized")
    
    def check_session_filter(self, current_hour: int, sessions: Dict) -> bool:
        """Check if current session allows trading"""
        # TODO: Implement session validation
        return True
    
    def check_spread_filter(self, spread_pips: float, threshold: float = 0.5) -> bool:
        """Check if spread is acceptable"""
        if spread_pips > threshold:
            logger.debug(f"Spread filter failed: {spread_pips} > {threshold}")
            return False
        return True
    
    def check_volatility_filter(self, atr: float, min_atr: float = 10, 
                               max_atr: float = 100) -> bool:
        """Check if volatility is within acceptable range"""
        if atr < min_atr or atr > max_atr:
            logger.debug(f"Volatility filter failed: ATR {atr} out of range")
            return False
        return True
    
    def check_news_filter(self, upcoming_news: bool) -> bool:
        """Check if high-impact news is coming"""
        if upcoming_news:
            logger.debug("News filter failed: High-impact news upcoming")
            return False
        return True
    
    def check_htf_bias_filter(self, htf_trend: str, signal_direction: str) -> bool:
        """Check if signal aligns with higher timeframe bias"""
        if htf_trend == "UPTREND" and signal_direction == "SELL":
            logger.debug("HTF bias filter failed: Selling in uptrend")
            return False
        if htf_trend == "DOWNTREND" and signal_direction == "BUY":
            logger.debug("HTF bias filter failed: Buying in downtrend")
            return False
        return True
    
    def check_premium_discount_filter(self, price: float, 
                                     session_high: float,
                                     session_low: float) -> str:
        """
        Determine if price is in premium or discount
        
        Returns:
            "PREMIUM" if above midline, "DISCOUNT" if below
        """
        midline = (session_high + session_low) / 2
        return "PREMIUM" if price > midline else "DISCOUNT"
    
    def apply_all_filters(self, filter_results: Dict) -> bool:
        """Apply all filters combined"""
        required_filters = [
            "session",
            "spread",
            "volatility",
            "news"
        ]
        
        for filter_name in required_filters:
            if not filter_results.get(filter_name, True):
                logger.debug(f"Filter failed: {filter_name}")
                return False
        
        return True
