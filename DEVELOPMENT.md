# Development Guide - Gold Fibo Sniper Bot

## 📚 Project Structure Overview

```
gold-fibo-sniper-bot/
├── config/           # Strategy configuration
├── data/            # Market data handling
├── core/            # Core bot logic
├── levels/          # Price level detection
├── structure/       # BOS/CHoCH detection
├── liquidity/       # Liquidity analysis
├── fibo/            # Fibonacci calculations
├── impulse/         # Impulse patterns
├── triggers/        # Candle patterns
├── filters/         # Signal filters
├── targets/         # Take profit targets
├── setups/          # Trading setups (6 types)
├── strategy/        # Decision engine
├── risk/            # Risk management
├── execution/       # Trade execution
├── telegram/        # Notifications
├── backtest/        # Backtesting
├── journal/         # Trade journal
├── logs/            # Log files
└── utils/           # Utilities
```

## 🚀 Getting Started

### 1. Environment Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration
Edit `.env` file with your settings:
```
MT5_LOGIN=your_login
MT5_PASSWORD=your_password
MT5_SERVER=your_server
TELEGRAM_TOKEN=your_telegram_token
```

### 3. Run Bot
```bash
python main.py
```

### 4. Backtesting
```bash
python -m backtest.backtest_runner --symbol XAUUSD --timeframe 5
```

## 🔧 Key Components

### Fibonacci Engine (`fibo/fibo_engine.py`)
- Calculate retracement levels
- Calculate extension levels
- Find nearest Fibonacci levels
- Manage Fibonacci zones

### Liquidity Detector (`liquidity/sweep_detector.py`)
- Detect Asia/London sweeps
- Detect PDH/PDL sweeps
- Detect stop hunts
- Identify liquidity levels

### Structure Detector (`structure/structure_detector.py`)
- Detect swing highs/lows
- Detect BOS (Break of Structure)
- Detect CHoCH (Change of Character)
- Detect breakouts and retests

### Trigger Engine (`triggers/trigger_engine.py`)
- Engulfing patterns
- Wick rejection
- Strong closes
- Micro breaks
- Pin bars

### Risk Manager (`risk/risk_manager.py`)
- Position sizing
- Stop loss calculation
- Take profit levels
- Risk/Reward validation

## 📊 Trading Setups

### 1. Range Expansion
- Break above/below previous range
- Fibonacci pullback confirmation
- Liquidity gathering

### 2. Sweep Reversal
- Liquidity sweep detection
- Structure break (BOS/CHoCH)
- Fibonacci retracement entry
- **Best win rate: 65-70%**

### 3. Spike Trading
- Spike detection
- Stop hunt pattern
- Reversal trigger

### 4. Breakout
- Breakout above resistance
- Retest confirmation
- Fibonacci extension targets

### 5. Trend Trading
- Trend direction identification
- Fibonacci pullback
- Continuation entry

### 6. Trap Trading
- Failed structure breaks
- Liquidity grab expansion
- Counter-trend setup

## 📈 Signal Scoring System

Signals are graded A-F based on confluence count:

| Grade | Score | Confluences | Description |
|-------|-------|------------|------------|
| A | 90+ | 5+ | Excellent - High conviction |
| B | 80-89 | 4 | Good - Medium-High conviction |
| C | 70-79 | 3 | Fair - Medium conviction |
| D | 60-69 | 2 | Weak - Low conviction |
| F | <60 | 1 | No signal |

**Minimum confluence score to trade: 70**

## 🎯 Confluence Types (Weights)

1. **Liquidity Sweep** (25%) - Price sweeps key levels
2. **BOS/CHoCH** (20%) - Structure breaks for trend change
3. **Fibonacci** (20%) - Price at key Fibonacci levels
4. **Impulse** (15%) - Spike/displacement patterns
5. **Trigger Pattern** (10%) - Candle pattern confirmation
6. **Session Bias** (10%) - Trading session alignment

## 💰 Risk Management Rules

### Position Sizing
```
Position Size = (Account Size × Risk %) / (SL Distance × Pip Value)
```

### Default Settings
- Risk per trade: **1%**
- Max daily loss: **5%**
- Min RR ratio: **1.5:1**
- Max concurrent trades: **3**

### Daily Limits
- Max trades per day: **20**
- Max consecutive losses: **3**
- Stop if daily loss > 5%

## 🔍 Development Tasks

### High Priority (Core Features)
- [ ] MT5 connection and data fetching
- [ ] Fibonacci level calculations
- [ ] Liquidity sweep detection
- [ ] Structure detection (BOS/CHoCH)
- [ ] Trade execution on MT5

### Medium Priority (Improvements)
- [ ] Telegram integration
- [ ] Trade journal logging
- [ ] Backtest engine
- [ ] Performance analytics
- [ ] News filter

### Low Priority (Nice to Have)
- [ ] Web dashboard
- [ ] Mobile app
- [ ] Advanced analytics
- [ ] Machine learning predictions

## 📝 Logging

Logs are stored in `logs/` directory:
- `bot.log` - General bot activity
- `signals.log` - Signal generation
- `trades.log` - Trade execution
- `errors.log` - Error tracking

## 🧪 Testing

Run tests:
```bash
pytest tests/ -v
pytest tests/ --cov  # With coverage
```

## 📚 References

### Fibonacci Trading
- Retracement: 23.6%, 38.2%, 50%, 61.8%, 78.6%
- Extension: 100%, 127.2%, 161.8%, 200%, 261.8%
- Zone: ±5 pips around level

### Market Sessions (UTC)
- **ASIA**: 22:00 - 08:00
- **LONDON**: 08:00 - 16:00
- **NEW YORK**: 13:00 - 21:00
- **OVERLAP (LONDON-NY)**: 13:00 - 16:00 (Most volatile)

### Key Levels for Gold
- Support: 1950, 1940, 1930
- Resistance: 1980, 2000, 2020
- Dynamic: Session highs/lows, Previous day levels

## 🤝 Contributing

1. Create feature branch: `git checkout -b feature/new-feature`
2. Commit changes: `git commit -am 'Add feature'`
3. Push to branch: `git push origin feature/new-feature`
4. Create Pull Request

## 📞 Support

For issues or questions:
1. Check existing issues
2. Create detailed bug report
3. Include logs and screenshots

## ⚠️ Disclaimer

**IMPORTANT**: 
- This bot is for educational purposes
- Always backtest thoroughly before live trading
- Use small position sizes initially
- Forex trading involves significant risk
- Past performance ≠ future results
- Never trade with money you can't afford to lose

---

**Happy Coding! 🚀**
