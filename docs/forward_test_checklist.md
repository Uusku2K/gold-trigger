# Phase 4.3 Forward Test Checklist

## Daily Operator Steps

1. Run `python scripts/validate_forward_mode.py`
2. Run `python scripts/start_forward_test.py`
3. Check Telegram forward status card
4. Run `python scripts/forward_status.py`
5. Check these files:
   - `journal/forward_test_summary.json`
   - `journal/daily_forward_reports/YYYY-MM-DD.json`
   - `journal/paper_trades.json`
   - `journal/setup_states.json`

## Daily Pass Criteria

- 3-5 paper trades/day target
- PF >= 1.5 target
- Total R should stay positive after enough trades
- no repeated market-open stale candle events
- no duplicate spam
- no critical health warnings
- no real execution

## Stop Test If

- Real Execution Allowed becomes TRUE
- repeated market-open stale candle events happen
- daily paper loss <= -3R
- consecutive losses >= 4
- journal writing fails
- Telegram health fails repeatedly
- duplicate blocks become excessive
