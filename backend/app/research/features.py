"""
Feature engineering for the alpha research engine.
All functions accept a prices DataFrame (dates x tickers) and return
the same shape, or a long-form Series/DataFrame.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


# ── Rolling helpers ──────────────────────────────────────────────────────────

def rolling_zscore(series: pd.Series, window: int) -> pd.Series:
    mu = series.rolling(window).mean()
    sd = series.rolling(window).std(ddof=1)
    return (series - mu) / sd.replace(0, np.nan)


# ── Price-based features ─────────────────────────────────────────────────────

def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return np.log(prices / prices.shift(1))


def momentum(prices: pd.DataFrame, lookback: int = 252, skip: int = 21) -> pd.DataFrame:
    """12-1 month momentum (skip last month to avoid short-term reversal)."""
    return prices.shift(skip) / prices.shift(lookback) - 1


def short_term_reversal(prices: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """Negative 1-week return = contrarian signal."""
    return -(prices / prices.shift(window) - 1)


def volatility(prices: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    ret = log_returns(prices)
    return ret.rolling(window).std() * np.sqrt(252)


def rsi(prices: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    delta = prices.diff()
    up = delta.clip(lower=0).rolling(window).mean()
    dn = (-delta.clip(upper=0)).rolling(window).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def macd_signal(prices: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    ema_fast = prices.ewm(span=fast, adjust=False).mean()
    ema_slow = prices.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False).mean()
    return macd - sig   # histogram


def bollinger_zscore(prices: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    mu = prices.rolling(window).mean()
    sd = prices.rolling(window).std()
    return (prices - mu) / sd.replace(0, np.nan)


def volume_relative(prices: pd.DataFrame, volumes: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """Volume relative to its moving average (proxy for interest)."""
    avg_vol = volumes.rolling(window).mean()
    return volumes / avg_vol.replace(0, np.nan)


# ── Cross-sectional features ─────────────────────────────────────────────────

def cross_sectional_zscore(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise each row (date) to mean=0, std=1 across tickers."""
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1), axis=0)


def rank_signal(df: pd.DataFrame) -> pd.DataFrame:
    """Rank-normalise each row to [-0.5, 0.5]."""
    return df.rank(axis=1, pct=True) - 0.5


# ── Factor exposures (Fama-French proxy) ────────────────────────────────────

def size_factor(market_caps: dict[str, float], tickers: list[str]) -> pd.Series:
    caps = pd.Series({t: market_caps.get(t, np.nan) for t in tickers})
    return -np.log(caps.replace(0, np.nan))   # small = high score


def value_factor(prices: pd.DataFrame, book_values: dict[str, float] | None = None) -> pd.Series:
    """Naive P/B proxy: use 52-week high / current price if no book data."""
    hi52 = prices.rolling(252).max().iloc[-1]
    current = prices.iloc[-1]
    return hi52 / current.replace(0, np.nan) - 1


# ── Feature matrix builder ───────────────────────────────────────────────────

def build_feature_matrix(
    prices: pd.DataFrame,
    volumes: pd.DataFrame | None = None,
    market_caps: dict[str, float] | None = None,
) -> pd.DataFrame:
    """
    Concatenate all features into a wide DataFrame ready for ML.
    Returns a MultiIndex (date, ticker) DataFrame with feature columns.
    """
    features: dict[str, pd.DataFrame] = {
        "mom_12_1": momentum(prices, 252, 21),
        "mom_1m": short_term_reversal(prices, 21),
        "mom_5d": short_term_reversal(prices, 5),
        "vol_21d": volatility(prices, 21),
        "rsi_14": rsi(prices, 14),
        "macd_hist": macd_signal(prices),
        "bb_zscore": bollinger_zscore(prices, 20),
    }
    if volumes is not None:
        features["vol_rel"] = volume_relative(prices, volumes)

    # cross-section normalise each feature
    cs_normed = {k: cross_sectional_zscore(v) for k, v in features.items()}

    # stack to long form
    long_frames = [
        v.stack().rename(k) for k, v in cs_normed.items()
    ]
    feat_df = pd.concat(long_frames, axis=1)
    feat_df.index.names = ["date", "ticker"]
    return feat_df.dropna()
