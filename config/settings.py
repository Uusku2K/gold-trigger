"""Runtime settings for the sniper bot."""

from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

MT5_LOGIN = os.getenv("MT5_LOGIN", "")
MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
MT5_SERVER = os.getenv("MT5_SERVER", "")

SYMBOL = os.getenv("SYMBOL", "XAUUSD")
TIMEFRAME = os.getenv("TIMEFRAME", "M1")
HTF_TIMEFRAME = os.getenv("HTF_TIMEFRAME", "M15")
CANDLES_LOOKBACK = int(os.getenv("CANDLES_LOOKBACK", "800"))
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "5"))

ENABLE_TELEGRAM = os.getenv("ENABLE_TELEGRAM", "true").lower() == "true"
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Safety first: auto trade must be off by default.
ENABLE_AUTO_TRADE = os.getenv("ENABLE_AUTO_TRADE", "false").lower() == "true"
PAPER_TRADE_MODE = os.getenv("PAPER_TRADE_MODE", "true").lower() == "true"
SIGNAL_DUPLICATE_COOLDOWN_MINUTES = int(os.getenv("SIGNAL_DUPLICATE_COOLDOWN_MINUTES", "60"))
PAPER_TRADE_EXPIRY_MINUTES = int(os.getenv("PAPER_TRADE_EXPIRY_MINUTES", "120"))
STALE_CANDLE_BUFFER_SECONDS = int(os.getenv("STALE_CANDLE_BUFFER_SECONDS", "20"))
SPREAD_ALERT_POINTS = float(os.getenv("SPREAD_ALERT_POINTS", "25"))
SPREAD_HIGH_MAX_MINUTES = int(os.getenv("SPREAD_HIGH_MAX_MINUTES", "10"))

FORWARD_TEST_ENABLED = os.getenv("FORWARD_TEST_ENABLED", "true").lower() == "true"
FORWARD_TEST_MIN_DAYS = int(os.getenv("FORWARD_TEST_MIN_DAYS", "5"))
FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN = float(os.getenv("FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN", "3"))
FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX = float(os.getenv("FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX", "5"))
FORWARD_TEST_MIN_PF = float(os.getenv("FORWARD_TEST_MIN_PF", "1.5"))
FORWARD_TEST_MAX_DAILY_LOSS_R = float(os.getenv("FORWARD_TEST_MAX_DAILY_LOSS_R", "-3"))
FORWARD_RUN_MODE = os.getenv("FORWARD_RUN_MODE", "false").lower() == "true"

HISTORICAL_FORWARD_REPLAY = os.getenv("HISTORICAL_FORWARD_REPLAY", "true").lower() == "true"
REPLAY_START_DATE = os.getenv("REPLAY_START_DATE", "2026-01-23")
REPLAY_END_DATE = os.getenv("REPLAY_END_DATE", "2026-05-10")
REPLAY_TIMEFRAME = os.getenv("REPLAY_TIMEFRAME", "M1")
REPLAY_SYMBOL = os.getenv("REPLAY_SYMBOL", "XAUUSD")
REPLAY_CANDLES_LOOKBACK = int(os.getenv("REPLAY_CANDLES_LOOKBACK", "800"))

LOCAL_TEST_MODE = os.getenv("LOCAL_TEST_MODE", "false").lower() == "true"
LOCAL_TEST_SCENARIO = os.getenv("LOCAL_TEST_SCENARIO", "")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
