"""
Performance metrics for strategy evaluation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from typing import Optional


def annualised_return(returns: pd.Series, periods: int = 252) -> float:
    total = (1 + returns).prod()
    n = len(returns)
    return float(total ** (periods / n) - 1) if n > 0 else 0.0


def annualised_vol(returns: pd.Series, periods: int = 252) -> float:
    return float(returns.std() * np.sqrt(periods))


def sharpe_ratio(returns: pd.Series, rf: float = 0.0, periods: int = 252) -> float:
    excess = returns - rf / periods
    if excess.std() == 0:
        return 0.0
    return float(excess.mean() / excess.std() * np.sqrt(periods))


def sortino_ratio(returns: pd.Series, rf: float = 0.0, periods: int = 252) -> float:
    excess = returns - rf / periods
    downside = excess[excess < 0].std()
    if downside == 0:
        return 0.0
    return float(excess.mean() / downside * np.sqrt(periods))


def max_drawdown(returns: pd.Series) -> float:
    cum = (1 + returns).cumprod()
    peak = cum.cummax()
    dd = (cum - peak) / peak
    return float(dd.min())


def calmar_ratio(returns: pd.Series, periods: int = 252) -> float:
    mdd = max_drawdown(returns)
    if mdd == 0:
        return 0.0
    return annualised_return(returns, periods) / abs(mdd)


def drawdown_series(returns: pd.Series) -> pd.Series:
    cum = (1 + returns).cumprod()
    peak = cum.cummax()
    return (cum - peak) / peak


def turnover(weights: pd.DataFrame) -> pd.Series:
    """One-way turnover (fraction of portfolio traded each period)."""
    return weights.diff().abs().sum(axis=1) / 2


def hit_rate(returns: pd.Series) -> float:
    return float((returns > 0).mean())


def information_ratio(
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series,
    periods: int = 252,
) -> float:
    active = strategy_returns - benchmark_returns
    if active.std() == 0:
        return 0.0
    return float(active.mean() / active.std() * np.sqrt(periods))


def summary_stats(
    returns: pd.Series,
    benchmark: Optional[pd.Series] = None,
    periods: int = 252,
) -> dict:
    stats = {
        "total_return": float((1 + returns).prod() - 1),
        "annualised_return": annualised_return(returns, periods),
        "annualised_vol": annualised_vol(returns, periods),
        "sharpe": sharpe_ratio(returns, periods=periods),
        "sortino": sortino_ratio(returns, periods=periods),
        "max_drawdown": max_drawdown(returns),
        "calmar": calmar_ratio(returns, periods),
        "hit_rate": hit_rate(returns),
        "n_days": int(len(returns)),
    }
    if benchmark is not None:
        bench = benchmark.reindex(returns.index).fillna(0)
        stats["information_ratio"] = information_ratio(returns, bench, periods)
        stats["benchmark_return"]  = float((1 + bench).prod() - 1)
        stats["alpha"] = stats["annualised_return"] - annualised_return(bench, periods)
    return stats
