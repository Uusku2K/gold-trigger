"""Session definitions in UTC."""

SESSIONS = {
    "ASIA": (0, 8),
    "LONDON": (8, 16),
    "NEW_YORK": (13, 21),
}


def detect_session(hour_utc: int) -> str:
    if 0 <= hour_utc < 8:
        return "ASIA"
    if 8 <= hour_utc < 13:
        return "LONDON"
    if 13 <= hour_utc < 16:
        return "LONDON_NEWYORK"
    if 16 <= hour_utc < 21:
        return "NEW_YORK"
    return "OFF_SESSION"
