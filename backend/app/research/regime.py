"""
Market regime detection.
Uses Hidden Markov Model (HMM) or rolling-volatility thresholds
to classify the current market into Bull / Bear / High-Vol regimes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from enum import Enum


class Regime(str, Enum):
    BULL = "bull"
    BEAR = "bear"
    HIGH_VOL = "high_vol"
    NEUTRAL = "neutral"


def rolling_regime(
    prices: pd.DataFrame,
    index_col: str = "SPY",
    vol_window: int = 21,
    trend_window: int = 63,
    vol_threshold: float = 0.20,   # annualised vol threshold
) -> pd.Series:
    """
    Simple rule-based regime:
      - Annualised vol > vol_threshold  → HIGH_VOL
      - Price above trend_window SMA    → BULL
      - Price below trend_window SMA    → BEAR
    """
    if index_col not in prices.columns:
        index_col = prices.columns[0]

    idx = prices[index_col]
    log_ret = np.log(idx / idx.shift(1))
    ann_vol = log_ret.rolling(vol_window).std() * np.sqrt(252)
    sma = idx.rolling(trend_window).mean()

    conditions = [
        ann_vol > vol_threshold,
        idx > sma,
        idx <= sma,
    ]
    choices = [Regime.HIGH_VOL, Regime.BULL, Regime.BEAR]

    regime_raw = np.select(conditions, choices, default=Regime.NEUTRAL)
    return pd.Series(regime_raw, index=prices.index, name="regime")


def regime_adjusted_signal(
    signal: pd.DataFrame,
    regime: pd.Series,
) -> pd.DataFrame:
    """
    Scale signal strength based on regime:
      - BULL:     full signal
      - BEAR:     reduce by 50 %
      - HIGH_VOL: reduce by 70 %
      - NEUTRAL:  full signal
    """
    scale_map = {
        Regime.BULL:     1.0,
        Regime.BEAR:     0.5,
        Regime.HIGH_VOL: 0.3,
        Regime.NEUTRAL:  1.0,
    }
    scales = regime.map(scale_map).reindex(signal.index).fillna(1.0)
    return signal.mul(scales, axis=0)


def regime_summary(regime: pd.Series) -> dict:
    counts = regime.value_counts(normalize=True)
    return {
        "current": str(regime.iloc[-1]),
        "distribution": {str(k): round(float(v), 4) for k, v in counts.items()},
        "bull_pct": round(float(counts.get(Regime.BULL, 0)), 4),
        "bear_pct": round(float(counts.get(Regime.BEAR, 0)), 4),
        "high_vol_pct": round(float(counts.get(Regime.HIGH_VOL, 0)), 4),
    }
