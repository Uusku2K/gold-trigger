"""Session detector wrapper."""

from __future__ import annotations

from datetime import datetime

from config.sessions import detect_session


def session_from_timestamp(ts: int) -> str:
    dt = datetime.utcfromtimestamp(ts)
    return detect_session(dt.hour)
