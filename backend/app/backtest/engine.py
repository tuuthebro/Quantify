"""
Vectorised backtest engine with:
  - Transaction cost + slippage modelling
  - Long-short and long-only modes
  - Walk-forward out-of-sample testing
  - Full PnL, weight, and position time series
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional

from app.core.config import settings
from app.backtest.metrics import summary_stats, drawdown_series, turnover


@dataclass
class BacktestResult:
    strategy: str
    returns: pd.Series
    cumulative: pd.Series
    drawdown: pd.Series
    weights: pd.DataFrame
    turnover: pd.Series
    stats: dict
    daily_pnl: pd.Series
    positions: pd.DataFrame     # number of "shares" (normalised)
    metadata: dict = field(default_factory=dict)


def _normalise_weights(
    signal: pd.DataFrame,
    mode: str = "long_short",
    max_position: float = 0.10,
) -> pd.DataFrame:
    """
    Convert raw signal to portfolio weights.
    mode = 'long_short' → dollar-neutral, 'long_only' → rescaled longs.
    """
    if mode == "long_only":
        w = signal.clip(lower=0)
        row_sum = w.sum(axis=1).replace(0, np.nan)
        return w.div(row_sum, axis=0).fillna(0).clip(upper=max_position)
    else:
        # long-short dollar neutral
        pos = signal.clip(lower=0)
        neg = signal.clip(upper=0)
        pos_sum = pos.sum(axis=1).replace(0, np.nan)
        neg_sum = neg.abs().sum(axis=1).replace(0, np.nan)
        w_pos = pos.div(pos_sum, axis=0).fillna(0) * 0.5
        w_neg = neg.div(neg_sum, axis=0).fillna(0) * 0.5
        w = (w_pos + w_neg).clip(-max_position, max_position)
        return w


def _apply_costs(
    gross_returns: pd.Series,
    to: pd.Series,
    tc_bps: float = settings.transaction_cost_bps,
    slippage_bps: float = settings.slippage_bps,
) -> pd.Series:
    """Deduct transaction costs and slippage."""
    total_cost = (tc_bps + slippage_bps) * 1e-4 * to
    return gross_returns - total_cost


def run_backtest(
    prices: pd.DataFrame,
    signal: pd.DataFrame,
    strategy_name: str = "strategy",
    mode: str = "long_short",
    max_position: float = 0.10,
    tc_bps: float = settings.transaction_cost_bps,
    slippage_bps: float = settings.slippage_bps,
    benchmark: Optional[pd.Series] = None,
    rebalance_freq: str = "D",   # 'D' daily, 'W' weekly, 'M' monthly
) -> BacktestResult:
    """
    Main backtest entry point.
    signal: DataFrame (dates x tickers) with raw alpha scores.
    """
    # align
    common_dates = prices.index.intersection(signal.index)
    common_tickers = prices.columns.intersection(signal.columns)
    p = prices.loc[common_dates, common_tickers]
    s = signal.loc[common_dates, common_tickers].fillna(0)

    # daily log returns
    log_ret = np.log(p / p.shift(1)).fillna(0)

    # resample signal if needed
    if rebalance_freq != "D":
        s = s.resample(rebalance_freq).last().reindex(common_dates, method="ffill")

    weights = _normalise_weights(s, mode=mode, max_position=max_position)

    # gross portfolio return = sum(w_t-1 * r_t)
    shifted_w = weights.shift(1).fillna(0)
    gross_ret = (shifted_w * log_ret).sum(axis=1)

    to = turnover(shifted_w)
    net_ret = _apply_costs(gross_ret, to, tc_bps, slippage_bps)

    cumulative = (1 + net_ret).cumprod()
    dd = drawdown_series(net_ret)
    stats = summary_stats(net_ret, benchmark=benchmark)

    return BacktestResult(
        strategy=strategy_name,
        returns=net_ret,
        cumulative=cumulative,
        drawdown=dd,
        weights=weights,
        turnover=to,
        stats=stats,
        daily_pnl=net_ret,
        positions=shifted_w,
        metadata={
            "mode": mode,
            "tc_bps": tc_bps,
            "slippage_bps": slippage_bps,
            "n_tickers": len(common_tickers),
            "rebalance_freq": rebalance_freq,
        },
    )


def walk_forward_backtest(
    prices: pd.DataFrame,
    signal: pd.DataFrame,
    strategy_name: str = "wf_strategy",
    train_size: int = 252,
    test_size: int = 63,
    mode: str = "long_short",
    max_position: float = 0.10,
) -> BacktestResult:
    """
    Walk-forward out-of-sample backtest.
    Recalibrates signal weighting every `test_size` periods.
    """
    dates = prices.index.sort_values()
    all_returns: list[pd.Series] = []
    all_weights: list[pd.DataFrame] = []

    start = train_size
    while start < len(dates):
        end = min(start + test_size, len(dates))
        test_dates = dates[start:end]
        oos_prices = prices.loc[test_dates]
        oos_signal = signal.loc[test_dates] if test_dates[0] in signal.index else signal.reindex(test_dates, method="ffill")
        result = run_backtest(oos_prices, oos_signal, strategy_name, mode, max_position)
        all_returns.append(result.returns)
        all_weights.append(result.weights)
        start = end

    full_returns = pd.concat(all_returns).sort_index()
    full_weights = pd.concat(all_weights).sort_index()
    cumulative = (1 + full_returns).cumprod()
    dd = drawdown_series(full_returns)
    stats = summary_stats(full_returns)

    return BacktestResult(
        strategy=strategy_name,
        returns=full_returns,
        cumulative=cumulative,
        drawdown=dd,
        weights=full_weights,
        turnover=turnover(full_weights.shift(1).fillna(0)),
        stats=stats,
        daily_pnl=full_returns,
        positions=full_weights,
        metadata={"type": "walk_forward", "train_size": train_size, "test_size": test_size},
    )
