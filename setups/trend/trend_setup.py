"""
Trend Continuation Setup
"""

import logging
from typing import Optional, Dict
from setups.base_setup import BaseSetup, SetupContext

logger = logging.getLogger(__name__)

class TrendSetup(BaseSetup):
    """
    Trend Continuation Strategy
    
    Trade pullback within trend
    1. Identify higher highs/higher lows (uptrend)
    2. Find Fibonacci pullback (38.2%, 50%, 61.8%)
    3. Confirm with trigger at pullback
    4. Take profit at next swing
    """
    
    def __init__(self):
        super().__init__("Trend Trading", "TREND")
        logger.info("TrendSetup initialized")
    
    def evaluate(self, market_data: Dict, analysis: Dict) -> Optional[SetupContext]:
        """Evaluate trend setup"""
        
        try:
            # Check trend direction
            trend = analysis.get("trend_direction")  # UPTREND or DOWNTREND
            if not trend:
                return None
            
            # Check Fibonacci pullback
            pullback_confirmed = analysis.get("fibo_pullback_confirmed", False)
            if not pullback_confirmed:
                return None
            
            # Check trigger at pullback
            trigger_at_pullback = analysis.get("trigger_at_pullback", False)
            if not trigger_at_pullback:
                return None
            
            entry = market_data.get("current_price", 0)
            
            if trend == "UPTREND":
                stop_loss = analysis.get("pullback_low") - 5
                take_profit = [
                    analysis.get("next_swing_high"),
                    analysis.get("swing_high_above"),
                    analysis.get("extension_target"),
                ]
            else:
                stop_loss = analysis.get("pullback_high") + 5
                take_profit = [
                    analysis.get("next_swing_low"),
                    analysis.get("swing_low_below"),
                    analysis.get("extension_target"),
                ]
            
            return SetupContext(
                entry_price=entry,
                stop_loss=stop_loss,
                take_profit=take_profit,
                confluence_count=3,
                confluence_types=["TREND", "FIBONACCI", "TRIGGER"],
                quality_score=75,
                risk_reward_ratio=2.0,
                reasons=[
                    f"Strong {trend.lower()}",
                    "Fibonacci pullback",
                    "Trigger pattern confirmed"
                ]
            )
            
        except Exception as e:
            logger.error(f"Error in evaluate: {str(e)}")
            return None
    
    def get_entry_signal(self) -> bool:
        return False
    
    def get_exit_signal(self) -> bool:
        return False
