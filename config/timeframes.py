"""
Timeframe configuration
"""

TIMEFRAMES = {
    1: {"name": "1-Minute", "use_case": "SCALPING", "signals_per_day": 50},
    5: {"name": "5-Minute", "use_case": "SCALPING", "signals_per_day": 20},
    15: {"name": "15-Minute", "use_case": "SCALPING", "signals_per_day": 8},
    60: {"name": "1-Hour", "use_case": "SWING", "signals_per_day": 3},
    240: {"name": "4-Hour", "use_case": "SWING", "signals_per_day": 1},
    1440: {"name": "Daily", "use_case": "POSITION", "signals_per_day": 0.2}
}

# Recommended combinations
TIMEFRAME_COMBINATIONS = {
    "scalping": [1, 5, 15],
    "swing_trading": [15, 60, 240],
    "position_trading": [60, 240, 1440]
}

def get_timeframe_info(tf: int) -> dict:
    """Get timeframe information"""
    return TIMEFRAMES.get(tf, {})

def is_scalping_timeframe(tf: int) -> bool:
    """Check if timeframe is suitable for scalping"""
    use_case = TIMEFRAMES.get(tf, {}).get("use_case")
    return use_case == "SCALPING"

def get_recommended_htf(tf: int) -> int:
    """Get recommended higher timeframe for bias"""
    if tf <= 5:
        return 60  # Use 1H as bias
    elif tf <= 60:
        return 240  # Use 4H as bias
    else:
        return 1440  # Use Daily as bias
