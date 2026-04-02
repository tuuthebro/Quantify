"""
Market data ingestion via yfinance.
Downloads OHLCV prices, computes returns, and caches parquet files.
"""
from __future__ import annotations

import os
import warnings
from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np
import yfinance as yf

from app.core.config import settings

warnings.filterwarnings("ignore")

DATA_DIR = Path(settings.data_dir)
PRICES_DIR = DATA_DIR / "prices"
PRICES_DIR.mkdir(parents=True, exist_ok=True)


def _cache_path(ticker: str) -> Path:
    return PRICES_DIR / f"{ticker.upper()}.parquet"


def fetch_ticker(
    ticker: str,
    start: str = settings.default_start,
    end: Optional[str] = None,
    force_refresh: bool = False,
) -> pd.DataFrame:
    """Return daily OHLCV dataframe for a single ticker."""
    path = _cache_path(ticker)
    if path.exists() and not force_refresh:
        df = pd.read_parquet(path)
        # if cached data is recent enough, return it
        if end is None or df.index[-1].strftime("%Y-%m-%d") >= end[:10]:
            return df

    t = yf.Ticker(ticker)
    df = t.history(start=start, end=end, auto_adjust=True)
    if df.empty:
        raise ValueError(f"No data returned for {ticker}")
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df = df[["Open", "High", "Low", "Close", "Volume"]].rename(
        columns=str.lower
    )
    df.to_parquet(path)
    return df


def fetch_universe(
    tickers: list[str] | None = None,
    start: str = settings.default_start,
    end: Optional[str] = None,
    force_refresh: bool = False,
) -> pd.DataFrame:
    """Return close-price DataFrame (columns = tickers, index = dates)."""
    tickers = tickers or settings.default_universe
    frames: dict[str, pd.Series] = {}
    for t in tickers:
        try:
            df = fetch_ticker(t, start=start, end=end, force_refresh=force_refresh)
            frames[t] = df["close"]
        except Exception as exc:
            print(f"[warn] Could not fetch {t}: {exc}")
    prices = pd.DataFrame(frames).sort_index().ffill().dropna(how="all")
    return prices


def compute_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Log returns."""
    return np.log(prices / prices.shift(1)).dropna()


def compute_market_caps(tickers: list[str] | None = None) -> dict[str, float]:
    """Fetch market caps from yfinance info."""
    tickers = tickers or settings.default_universe
    caps: dict[str, float] = {}
    for t in tickers:
        try:
            info = yf.Ticker(t).fast_info
            caps[t] = float(getattr(info, "market_cap", 0) or 0)
        except Exception:
            caps[t] = 0.0
    return caps
