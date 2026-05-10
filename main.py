"""Entry point."""

from __future__ import annotations

import os

from config import settings
from backtest.dev_scenarios import run_scenarios
from core.bot_loop import BotLoop


def _yn(value: bool) -> str:
    return "ON" if value else "OFF"


def print_forward_test_safety_check(bot: BotLoop) -> None:
    check = bot.get_forward_safety_check()
    print("FORWARD TEST SAFETY CHECK")
    print(f"- Paper Mode: {_yn(check['paper_mode'])}")
    print(f"- Auto Trade: {_yn(check['auto_trade'])}")
    print(f"- Forward Run Mode: {_yn(check['forward_run_mode'])}")
    print(f"- Telegram: {_yn(check['telegram'])}")
    print(f"- Forward Test: {_yn(check['forward_test'])}")
    print(f"- Real Execution Allowed: {str(check['real_execution_allowed']).upper()}")
    print(f"- Market Status: {check['market_status']}")
    print(f"- Candle Fresh: {str(check['candle_fresh']).upper()}")
    print(f"- Journal Writable: {str(check['journal_writable']).upper()}")
    print(f"- Setup State Store Writable: {str(check['setup_state_store_writable']).upper()}")
    print(f"- Paper Executor Writable: {str(check['paper_executor_writable']).upper()}")

    if check["real_execution_allowed"]:
        print("!!! CRITICAL WARNING: REAL EXECUTION IS CURRENTLY ALLOWED !!!")


def _real_execution_override_enabled() -> bool:
    return os.getenv("FORWARD_ALLOW_REAL_EXECUTION_OVERRIDE", "false").lower() == "true"


if __name__ == "__main__":
    if settings.LOCAL_TEST_MODE:
        run_scenarios(settings.LOCAL_TEST_SCENARIO)
        raise SystemExit(0)

    bot = BotLoop()
    print_forward_test_safety_check(bot)

    start_check = bot.get_forward_safety_check()
    if start_check["real_execution_allowed"] and not _real_execution_override_enabled():
        raise SystemExit("Startup blocked: Real execution is allowed. Set safe flags or explicit override.")

    if settings.FORWARD_RUN_MODE:
        if not settings.PAPER_TRADE_MODE:
            raise SystemExit("FORWARD_RUN_MODE requires PAPER_TRADE_MODE=true")
        bot.run()
    else:
        # One cycle keeps safe testability when not in loop mode.
        print(bot.run_once())
