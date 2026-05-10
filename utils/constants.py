"""
Development Constants
"""

# Fibonacci Levels
FIBO_CLASSIC = [0.236, 0.382, 0.5, 0.618, 0.786]
FIBO_EXTENSIONS = [1.0, 1.272, 1.618, 2.0, 2.618]

# Price in Pips
GOLD_TICK_VALUE = 0.10  # 1 pip for GOLD = $0.10 per lot
FOREX_TICK_VALUE = 0.0001  # 1 pip for standard pairs

# Risk Management
DEFAULT_RISK_PER_TRADE = 1.0  # 1% of account
MIN_RR_RATIO = 1.5  # Minimum reward/risk ratio
MAX_RISK_PER_TRADE = 2.0  # 2% max

# Position Management
DEFAULT_POSITION_SIZE = 0.1  # 0.1 lot
MIN_POSITION_SIZE = 0.01  # 0.01 lot
MAX_POSITION_SIZE = 1.0  # 1.0 lot

# Time Constants
ASIA_SESSION = (22, 8)  # 22:00 - 08:00 UTC
LONDON_SESSION = (8, 16)  # 08:00 - 16:00 UTC
NY_SESSION = (13, 21)  # 13:00 - 21:00 UTC

# Quality Scores
SIGNAL_EXCELLENT = 90  # Grade A
SIGNAL_GOOD = 80  # Grade B
SIGNAL_FAIR = 70  # Grade C
SIGNAL_WEAK = 60  # Grade D
SIGNAL_MINIMUM = 70  # Minimum to trade
