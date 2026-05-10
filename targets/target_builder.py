"""
Target Builder - Build take profit levels
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

class TargetBuilder:
    """Build take profit targets"""
    
    def __init__(self):
        logger.info("TargetBuilder initialized")
    
    def build_fibo_targets(self, entry: float, swing_low: float, 
                          swing_high: float, direction: str) -> List[float]:
        """Build targets based on Fibonacci extensions"""
        
        if direction == "BUY":
            # Buy targets above entry
            targets = [
                entry + (swing_high - swing_low) * 0.618,  # 61.8% extension
                entry + (swing_high - swing_low) * 1.0,    # 100%
                entry + (swing_high - swing_low) * 1.618,  # 161.8%
            ]
        else:
            # Sell targets below entry
            targets = [
                entry - (swing_high - swing_low) * 0.618,
                entry - (swing_high - swing_low) * 1.0,
                entry - (swing_high - swing_low) * 1.618,
            ]
        
        return targets
    
    def build_liquidity_targets(self, entry: float, liquidity_levels: List[float],
                               direction: str) -> List[float]:
        """Build targets based on liquidity levels"""
        
        targets = []
        for level in sorted(liquidity_levels):
            if direction == "BUY" and level > entry:
                targets.append(level)
            elif direction == "SELL" and level < entry:
                targets.append(level)
        
        return targets[:3]  # Take top 3 targets
    
    def build_rr_targets(self, entry: float, stop_loss: float,
                        rr_ratios: List[float] = [1.0, 2.0, 3.0]) -> List[float]:
        """Build targets based on risk/reward ratios"""
        
        risk = abs(entry - stop_loss)
        targets = []
        
        for ratio in rr_ratios:
            if entry > stop_loss:  # Buy
                targets.append(entry + (risk * ratio))
            else:  # Sell
                targets.append(entry - (risk * ratio))
        
        return targets
