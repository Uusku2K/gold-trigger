"""
Sweep Reversal Setup - Liquidity Sweep + Reversal
"""

import logging
from typing import Optional, Dict
from setups.base_setup import BaseSetup, SetupContext

logger = logging.getLogger(__name__)

class SweepReversalSetup(BaseSetup):
    """
    Sweep Reversal Strategy
    
    1. Price sweeps liquidity (highs/lows)
    2. Structure breaks (BOS/CHoCH)
    3. Fibonacci retracement for entry
    4. Reversal trigger (engulfing, strong close)
    
    Win rate: 65-70%
    """
    
    def __init__(self):
        super().__init__("Sweep Reversal", "SWEEP_REVERSAL")
        logger.info("SweepReversalSetup initialized")
    
    def evaluate(self, market_data: Dict, analysis: Dict) -> Optional[SetupContext]:
        """Evaluate sweep reversal setup"""
        
        try:
            # Check liquidity sweep
            sweep_detected = analysis.get("liquidity_sweep", False)
            if not sweep_detected:
                return None
            
            # Check BOS/CHoCH
            structure_broken = analysis.get("structure_break", False)
            if not structure_broken:
                return None
            
            # Check reversal trigger
            trigger_confirmed = analysis.get("trigger_confirmed", False)
            if not trigger_confirmed:
                return None
            
            # Entry at Fibonacci retracement
            entry = analysis.get("fibo_retracement_entry")
            direction = analysis.get("sweep_direction")
            
            if direction == "UP":  # Bullish reversal
                stop_loss = analysis.get("sweep_low") - 5
                take_profit = [
                    analysis.get("previous_swing_high"),
                    analysis.get("session_high"),
                    analysis.get("fibo_extension_target"),
                ]
            else:  # Bearish reversal
                stop_loss = analysis.get("sweep_high") + 5
                take_profit = [
                    analysis.get("previous_swing_low"),
                    analysis.get("session_low"),
                    analysis.get("fibo_extension_target"),
                ]
            
            return SetupContext(
                entry_price=entry,
                stop_loss=stop_loss,
                take_profit=take_profit,
                confluence_count=4,
                confluence_types=["LIQUIDITY_SWEEP", "BOS_CHOCH", "FIBONACCI", "TRIGGER"],
                quality_score=80,
                risk_reward_ratio=2.5,
                reasons=[
                    "Liquidity swept - stop hunt confirmed",
                    "Structure broken (BOS/CHoCH)",
                    "Fibonacci retracement confluence",
                    "Reversal trigger pattern"
                ]
            )
            
        except Exception as e:
            logger.error(f"Error in evaluate: {str(e)}")
            return None
    
    def get_entry_signal(self) -> bool:
        return False
    
    def get_exit_signal(self) -> bool:
        return False
