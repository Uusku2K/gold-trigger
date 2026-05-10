"""
Default symbols configuration
"""

SYMBOLS = {
    "XAUUSD": {
        "name": "Gold",
        "type": "COMMODITY",
        "min_pip_value": 0.10,
        "spread_average": 0.3,
        "trading_hours": "24h",
        "recommended_timeframes": [1, 5, 15, 60]
    },
    "EURUSD": {
        "name": "Euro/US Dollar",
        "type": "FOREX",
        "min_pip_value": 0.0001,
        "spread_average": 0.1,
        "trading_hours": "24h",
        "recommended_timeframes": [1, 5, 15, 60]
    },
    "GBPUSD": {
        "name": "British Pound/US Dollar",
        "type": "FOREX",
        "min_pip_value": 0.0001,
        "spread_average": 0.15,
        "trading_hours": "24h",
        "recommended_timeframes": [1, 5, 15, 60]
    },
    "AUDUSD": {
        "name": "Australian Dollar/US Dollar",
        "type": "FOREX",
        "min_pip_value": 0.0001,
        "spread_average": 0.2,
        "trading_hours": "24h",
        "recommended_timeframes": [1, 5, 15, 60]
    }
}

def get_symbol_info(symbol: str) -> dict:
    """Get symbol information"""
    return SYMBOLS.get(symbol, {})

def is_symbol_supported(symbol: str) -> bool:
    """Check if symbol is supported"""
    return symbol in SYMBOLS

def get_pip_value(symbol: str) -> float:
    """Get pip value for symbol"""
    return SYMBOLS.get(symbol, {}).get("min_pip_value", 0.0001)
