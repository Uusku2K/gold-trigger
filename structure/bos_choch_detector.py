"""Combined BOS/CHoCH detector."""

from __future__ import annotations

import pandas as pd

from structure.bos_detector import detect_bos
from structure.choch_detector import detect_choch


def detect_bos_choch(df: pd.DataFrame) -> dict:
    bos_up, bos_down = detect_bos(df)
    choch_up, choch_down = detect_choch(df)
    return {
        "bos_up": bos_up,
        "bos_down": bos_down,
        "choch_up": choch_up,
        "choch_down": choch_down,
    }
