"""
Signal generation: momentum, mean-reversion, factor, stat-arb.
Each signal function returns a DataFrame (dates x tickers) with
values in [-1, 1] roughly, where positive = long, negative = short.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional

from app.research.features import (
    momentum, short_term_reversal, bollinger_zscore,
    rsi, macd_signal, volatility, rank_signal, cross_sectional_zscore,
)


@dataclass
class SignalResult:
    name: str
    signal: pd.DataFrame              # dates x tickers, raw signal
    ranked: pd.DataFrame              # cross-section rank-normalised
    z_scores: pd.DataFrame            # z-scored across time
    metadata: dict = field(default_factory=dict)


# ── Individual signal generators ─────────────────────────────────────────────

def momentum_signal(prices: pd.DataFrame, lookback: int = 252, skip: int = 21) -> SignalResult:
    raw = momentum(prices, lookback, skip)
    return SignalResult(
        name="momentum",
        signal=raw,
        ranked=rank_signal(raw),
        z_scores=cross_sectional_zscore(raw),
        metadata={"lookback": lookback, "skip": skip},
    )


def mean_reversion_signal(prices: pd.DataFrame, window: int = 20) -> SignalResult:
    raw = -bollinger_zscore(prices, window)   # revert to mean → flip sign
    return SignalResult(
        name="mean_reversion",
        signal=raw,
        ranked=rank_signal(raw),
        z_scores=cross_sectional_zscore(raw),
        metadata={"window": window},
    )


def rsi_signal(prices: pd.DataFrame, window: int = 14) -> SignalResult:
    r = rsi(prices, window)
    # oversold (<30) → buy, overbought (>70) → sell
    raw = -(r - 50) / 50
    return SignalResult(
        name="rsi_contrarian",
        signal=raw,
        ranked=rank_signal(raw),
        z_scores=cross_sectional_zscore(raw),
        metadata={"window": window},
    )


def macd_trend_signal(prices: pd.DataFrame) -> SignalResult:
    raw = macd_signal(prices)
    return SignalResult(
        name="macd_trend",
        signal=raw,
        ranked=rank_signal(raw),
        z_scores=cross_sectional_zscore(raw),
        metadata={},
    )


def low_vol_signal(prices: pd.DataFrame, window: int = 63) -> SignalResult:
    """Low-volatility factor: prefer low-vol stocks."""
    vol = volatility(prices, window)
    raw = -vol   # lower vol = higher signal
    return SignalResult(
        name="low_volatility",
        signal=raw,
        ranked=rank_signal(raw),
        z_scores=cross_sectional_zscore(raw),
        metadata={"window": window},
    )


# ── Statistical Arbitrage (pairs) ────────────────────────────────────────────

def stat_arb_pairs(
    prices: pd.DataFrame,
    pair: tuple[str, str],
    window: int = 60,
) -> pd.Series:
    """
    Cointegration-based pairs signal for a given (ticker_a, ticker_b).
    Returns a series of spread z-scores; >0 → A cheap / B expensive.
    """
    a, b = pair
    if a not in prices.columns or b not in prices.columns:
        raise ValueError(f"Tickers {a} or {b} not in prices DataFrame")

    log_a = np.log(prices[a])
    log_b = np.log(prices[b])
    # rolling OLS hedge ratio
    hedge = (
        log_a.rolling(window).cov(log_b)
        / log_b.rolling(window).var()
    )
    spread = log_a - hedge * log_b
    spread_z = (spread - spread.rolling(window).mean()) / spread.rolling(window).std()
    return spread_z.rename(f"stat_arb_{a}_{b}")


# ── Combined signal ───────────────────────────────────────────────────────────

SIGNAL_REGISTRY: dict[str, callable] = {
    "momentum": momentum_signal,
    "mean_reversion": mean_reversion_signal,
    "rsi_contrarian": rsi_signal,
    "macd_trend": macd_trend_signal,
    "low_volatility": low_vol_signal,
}


def combined_alpha(
    prices: pd.DataFrame,
    weights: Optional[dict[str, float]] = None,
) -> pd.DataFrame:
    """
    Blend multiple signals with equal weights (or supplied weights).
    Returns a DataFrame of composite signal scores (dates x tickers).
    """
    default_w = {k: 1.0 for k in SIGNAL_REGISTRY}
    w = weights or default_w
    total = sum(w.values())

    composite = None
    for name, fn in SIGNAL_REGISTRY.items():
        if name not in w or w[name] == 0:
            continue
        result = fn(prices)
        contrib = result.ranked * (w[name] / total)
        composite = contrib if composite is None else composite.add(contrib, fill_value=0)

    return composite if composite is not None else pd.DataFrame()


def rank_signals_by_edge(
    prices: pd.DataFrame,
    forward_window: int = 21,
) -> pd.DataFrame:
    """
    For each signal, compute IC (information coefficient) vs. forward returns.
    Returns a summary DataFrame sorted by mean IC.
    """
    fwd_ret = np.log(prices.shift(-forward_window) / prices)
    rows = []
    for name, fn in SIGNAL_REGISTRY.items():
        result = fn(prices)
        sig = result.ranked
        # cross-section IC each day
        daily_ic = sig.corrwith(fwd_ret, axis=1).dropna()
        rows.append({
            "signal": name,
            "mean_ic": daily_ic.mean(),
            "ic_std": daily_ic.std(),
            "ir": daily_ic.mean() / (daily_ic.std() + 1e-9),
            "pct_positive": (daily_ic > 0).mean(),
        })
    return pd.DataFrame(rows).sort_values("ir", ascending=False).reset_index(drop=True)
