# Gold Fibo Sniper Bot 🚀

**Fibonacci + Liquidity Sweep + BOS/CHoCH** стратегийн дээр суурилсан профессиональ Forex Scalping Bot

## ✨ Онцлогууд

- 📊 **Fibonacci Analysis** - Retracement, Extension, Pullback
- 💧 **Liquidity Detection** - Sweep, Stop Hunt, Grab шинжилгээ
- 🔄 **Structure Analysis** - BOS/CHoCH, Breakout, Trend detection
- ⚡ **Scalping Focused** - 1м, 5м, 15м timeframes
- 🎯 **Risk Management** - Position sizing, SL/TP автоматик
- 📱 **Telegram Integration** - Real-time signals уведомлал
- 📈 **Backtesting Engine** - Стратеги сорилго хийх
- 📊 **Performance Tracking** - Detailed journal болон report

## 🏗️ Структур

```
gold-fibo-sniper-bot/
├── config/          # Тохиргоо файлууд
├── data/           # Үнийн өгөгдөл, cache
├── core/           # Үндсэн logic
├── levels/         # Үнийн түвшнүүд (Range, Fibo, гм)
├── structure/      # BOS, CHoCH, Swing detection
├── liquidity/      # Sweep, Stop hunt шинжилгээ
├── fibo/           # Fibonacci calculation
├── impulse/        # Spike, Displacement detection
├── triggers/       # Candle patterns
├── filters/        # Entry/Exit сүүлэх шүүлтүүрүүд
├── targets/        # Take Profit builder
├── setups/         # Trading setup логик
├── strategy/       # Decision engine
├── risk/           # Risk management
├── execution/      # MT5 торгуулалт
├── telegram/       # Signal notification
├── backtest/       # Backtesting
├── journal/        # Trade journal
├── logs/           # Log файлууд
└── utils/          # Helper функцүүд
```

## 🚀 Эхлүүлэх

### 1. Python орнуулах (3.9+)
```bash
python --version
```

### 2. Virtual Environment үүсгэх
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Dependencies суулгах
```bash
pip install -r requirements.txt
```

### 4. .env файл тохируулах
```
MT5_LOGIN=your_login
MT5_PASSWORD=your_password
MT5_SERVER=your_server
TELEGRAM_TOKEN=your_token
```

### 5. Bot үйлдэл эхлүүлэх
```bash
python main.py
```

## ⚙️ Тохиргоо

### config/settings.py
```python
# Основные параметры
SYMBOL = "XAUUSD"  # Gold
TIMEFRAME = 5      # Минуты
ACCOUNT_SIZE = 1000
RISK_PER_TRADE = 1  # 1% риска на сделку
```

### config/strategy_flags.py
```python
# Strategy фильтры
USE_LIQUIDITY_SWEEP = True
USE_BOS_CHOCH = True
USE_FIBONACCI = True
MIN_CONFLUENCE = 3
```

## 🎯 Trading Logic

### Sигналы генерации

1. **Liquidity Sweep Detection**
   - ASIA HIGH/LOW sweep
   - Previous Day High/Low sweep
   - Equal High/Low sweep

2. **Structure Analysis**
   - BOS (Break of Structure) тогтоолт
   - CHoCH (Change of Character) тогтоолт
   - Trend direction

3. **Fibonacci Confirmation**
   - Pullback үр дүн
   - Extension targets
   - Retracement levels

4. **Entry Triggers**
   - Engulfing pattern
   - Wick rejection
   - Micro break
   - Strong close

### Risk Management

- **Position Sizing** - Kelly criterion эсвэл fixed %
- **Stop Loss** - Fibonacci эсвэл structure уур
- **Take Profit** - Multi-level TP
- **Daily Guard** - Max daily loss limit
- **Exposure Guard** - Max concurrent positions

## 📊 Backtesting

```bash
python -m backtest.backtest_runner --symbol XAUUSD --timeframe 5
```

## 📱 Telegram Notifications

- Trade signals
- Market status
- Performance updates
- Alerts болон warnings

## 📈 Performance Tracking

- Trade journal (CSV export)
- Daily/Weekly reports
- Win rate, Profit factor metrics
- Drawdown analysis

## 📝 Лог файлууд

```
logs/
├── bot.log          # General bot activity
├── signals.log      # Signal generation
├── trades.log       # Trade execution
└── errors.log       # Error tracking
```

## ⚠️ Сайн ёс

1. **Үнэ мэдэлэл эхлүүлэхийн өмнө backtest хийх**
2. **Live торгуулалтыг жижиг суваг дээр эхлүүлэх**
3. **Risk management үргэлж идэвхтэй**
4. **Telegram alerts байнга шалгах**

## 🐛 Засварлалт

Алдаа олсон эсвэл сайжруулалтын санал байвал issue нээх.

## Phase 4.3 Forward Test Run

This phase is for controlled paper-live validation for 5-10 trading days. No strategy optimization is done here.

### .env Setup

Set these values for safe forward operation:

```env
PAPER_TRADE_MODE=true
ENABLE_AUTO_TRADE=false
FORWARD_TEST_ENABLED=true
FORWARD_RUN_MODE=true
ENABLE_TELEGRAM=true
```

Recommended forward protocol settings:

```env
FORWARD_TEST_MIN_DAYS=5
FORWARD_TEST_TARGET_TRADES_PER_DAY_MIN=3
FORWARD_TEST_TARGET_TRADES_PER_DAY_MAX=5
FORWARD_TEST_MIN_PF=1.5
FORWARD_TEST_MAX_DAILY_LOSS_R=-3
```

### How To Run

1. Safety validation:

```bash
python scripts/validate_forward_mode.py
```

2. Run forward mode:

```bash
python main.py
```

On startup the bot prints `FORWARD TEST SAFETY CHECK` including real execution allowance and writable checks.

### Daily Files To Check

- journal/forward_test_summary.json
- journal/daily_forward_reports/YYYY-MM-DD.json
- journal/paper_trades.json
- journal/setup_states.json

### Telegram Forward Status Fields

- Paper Mode / Auto Trade: must remain ON/OFF respectively for this phase.
- Forward Verdict: PASS / WATCH / FAIL.
- Forward Days, Paper Trades, Avg Trades/Day, Current PF, Total R: core progress metrics.
- Today Signals / Today W-L / Today PnL: daily operating health.
- Duplicate Blocks Today / Last Duplicate Reason: anti-spam protection visibility.
- Market Status / Candle Fresh / Stale Reason / Warning Level: data-feed and session health.
- Last Signal / Last Rejection: immediate operator context.

### When To Stop Forward Test

Stop and investigate if any persists:

- critical health issues
- repeated open-market stale candle events
- daily loss guard repeatedly triggered
- forward verdict becomes FAIL

### When To Move To Phase 5

Proceed only after forward pass criteria are met:

- minimum 5 trading days
- average 3-5 paper trades/day
- profit factor >= 1.5
- total R positive
- no critical health issue
- no duplicate spam pattern
- no repeated open-market stale candle problem

## 📄 License

MIT License

---

**⚠️ DISCLAIMER**: Энэ софтвэр үр дүнтэй сорилгогдсон боловч, forex торгуулалт үргэлж эрсдэлтэй. Өөрийн хариуцлагын дээр ашигла.

🚀 **Happy Trading!**
