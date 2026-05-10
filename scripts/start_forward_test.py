"""Operator helper to start safe forward paper test runs."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import settings
from core.bot_loop import BotLoop
from main import print_forward_test_safety_check


def _run_validation() -> None:
    cmd = [sys.executable, str(ROOT / "scripts" / "validate_forward_mode.py")]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout.strip())
    if result.stderr:
        print(result.stderr.strip())
    if result.returncode != 0:
        raise SystemExit("Forward start aborted: validate_forward_mode failed.")


def _check_required_flags() -> None:
    expected = {
        "PAPER_TRADE_MODE": "true",
        "ENABLE_AUTO_TRADE": "false",
        "FORWARD_TEST_ENABLED": "true",
        "FORWARD_RUN_MODE": "true",
        "ENABLE_TELEGRAM": "true",
    }

    issues: list[str] = []
    for key, want in expected.items():
        got = os.getenv(key, "").strip().lower()
        if got != want:
            issues.append(f"{key} expected '{want}', got '{got or 'unset'}'")

    if issues:
        print("Forward start blocked by env flag mismatch:")
        for i, issue in enumerate(issues, start=1):
            print(f"{i}. {issue}")
        raise SystemExit(1)


def main() -> None:
    _run_validation()
    _check_required_flags()

    bot = BotLoop()
    print_forward_test_safety_check(bot)
    check = bot.get_forward_safety_check()

    if check["real_execution_allowed"]:
        raise SystemExit("Forward start blocked: Real execution allowed is TRUE.")

    if not settings.PAPER_TRADE_MODE:
        raise SystemExit("Forward start blocked: PAPER_TRADE_MODE must be true.")
    if settings.ENABLE_AUTO_TRADE:
        raise SystemExit("Forward start blocked: ENABLE_AUTO_TRADE must be false.")
    if not settings.FORWARD_RUN_MODE:
        raise SystemExit("Forward start blocked: FORWARD_RUN_MODE must be true.")

    print("Starting forward paper loop...")
    bot.run()


if __name__ == "__main__":
    main()
