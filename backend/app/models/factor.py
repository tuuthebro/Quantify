"""
Factor model: PCA-based statistical factor exposures + residual alpha.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from dataclasses import dataclass


@dataclass
class FactorModelResult:
    factor_returns: pd.DataFrame    # dates x n_factors
    loadings: pd.DataFrame          # tickers x n_factors
    residuals: pd.DataFrame         # idiosyncratic returns (dates x tickers)
    explained_variance: np.ndarray


def fit_pca_factor_model(
    returns: pd.DataFrame,
    n_factors: int = 5,
) -> FactorModelResult:
    """
    Fit a PCA factor model on the returns matrix.
    Returns factor returns, loadings, and idiosyncratic residuals.
    """
    R = returns.dropna()
    pca = PCA(n_components=n_factors)
    factor_scores = pca.fit_transform(R.values)          # T x k
    loadings_mat  = pca.components_.T                    # N x k

    factor_returns = pd.DataFrame(
        factor_scores,
        index=R.index,
        columns=[f"F{i+1}" for i in range(n_factors)],
    )
    loadings = pd.DataFrame(
        loadings_mat,
        index=R.columns,
        columns=[f"F{i+1}" for i in range(n_factors)],
    )
    reconstructed = factor_scores @ pca.components_
    residuals = pd.DataFrame(
        R.values - reconstructed,
        index=R.index,
        columns=R.columns,
    )
    return FactorModelResult(
        factor_returns=factor_returns,
        loadings=loadings,
        residuals=residuals,
        explained_variance=pca.explained_variance_ratio_,
    )


def factor_exposure_signal(
    returns: pd.DataFrame,
    n_factors: int = 5,
    window: int = 126,
) -> pd.DataFrame:
    """
    Rolling factor model; residual momentum as a signal.
    Stocks with high recent residual returns → long; low → short.
    """
    signals = {}
    for end_loc in range(window, len(returns)):
        window_ret = returns.iloc[end_loc - window: end_loc]
        res = fit_pca_factor_model(window_ret, n_factors).residuals
        # cumulative residual over last 21 days
        idio_mom = res.iloc[-21:].sum()
        date = returns.index[end_loc]
        signals[date] = idio_mom
    sig_df = pd.DataFrame(signals).T
    sig_df.index = pd.to_datetime(sig_df.index)
    return sig_df


def covariance_matrix(
    returns: pd.DataFrame,
    method: str = "shrinkage",
    window: int = 63,
) -> np.ndarray:
    """
    Compute covariance matrix with optional Ledoit-Wolf shrinkage.
    """
    R = returns.iloc[-window:].dropna()
    if method == "shrinkage":
        from sklearn.covariance import LedoitWolf
        lw = LedoitWolf().fit(R.values)
        return lw.covariance_
    return np.cov(R.values.T)
