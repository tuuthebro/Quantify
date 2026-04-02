"""
Kalman filter state estimation for:
  - Dynamic hedge ratios (pairs / stat-arb)
  - Smoothed price trend estimation
  - Signal noise reduction
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from dataclasses import dataclass


@dataclass
class KalmanState:
    """Holds the running Kalman state (mu, P)."""
    mu: np.ndarray    # state mean
    P: np.ndarray     # state covariance


class KalmanFilter1D:
    """
    Univariate local-level Kalman filter.
    State: x_t = x_{t-1} + w_t   (random walk)
    Obs:   y_t = x_t + v_t
    """
    def __init__(self, Q: float = 1e-4, R: float = 1e-2):
        self.Q = Q   # process noise variance
        self.R = R   # observation noise variance
        self._x: float | None = None
        self._P: float = 1.0

    def step(self, y: float) -> float:
        if self._x is None:
            self._x = y
        # predict
        x_pred = self._x
        P_pred = self._P + self.Q
        # update
        K = P_pred / (P_pred + self.R)
        self._x = x_pred + K * (y - x_pred)
        self._P = (1 - K) * P_pred
        return self._x

    def filter_series(self, series: pd.Series) -> pd.Series:
        vals = [self.step(v) for v in series.values]
        return pd.Series(vals, index=series.index, name=f"kalman_{series.name}")


class KalmanHedgeRatio:
    """
    Dynamic hedge ratio estimation via Kalman filter.
    Models: y_t = beta_t * x_t + alpha_t + eps_t
    State:  [alpha, beta]
    """
    def __init__(self, delta: float = 1e-4, R_obs: float = 1e-2):
        self.delta = delta
        self.R_obs = R_obs
        self._theta = np.zeros(2)           # [alpha, beta]
        self._P = np.eye(2) * 10.0
        self._Q = np.eye(2) * delta / (1 - delta)

    def step(self, y: float, x: float) -> tuple[float, float]:
        """Returns (alpha, beta) estimates for this step."""
        F = np.array([1.0, x])
        # predict
        P_pred = self._P + self._Q
        # innovation
        yhat = F @ self._theta
        S = F @ P_pred @ F + self.R_obs
        K = P_pred @ F / S
        # update
        self._theta = self._theta + K * (y - yhat)
        self._P = (np.eye(2) - np.outer(K, F)) @ P_pred
        return float(self._theta[0]), float(self._theta[1])

    def filter_pair(
        self, log_y: pd.Series, log_x: pd.Series
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        """
        Run filter over a pair; returns (alpha, beta, spread) Series.
        """
        alphas, betas, spreads = [], [], []
        for t in log_y.index:
            a, b = self.step(log_y[t], log_x[t])
            alphas.append(a)
            betas.append(b)
            spreads.append(log_y[t] - b * log_x[t] - a)
        idx = log_y.index
        return (
            pd.Series(alphas, index=idx, name="alpha"),
            pd.Series(betas,  index=idx, name="beta"),
            pd.Series(spreads, index=idx, name="spread"),
        )


def kalman_smooth_prices(prices: pd.DataFrame, Q: float = 1e-4, R: float = 1e-2) -> pd.DataFrame:
    """Apply 1-D Kalman filter column-wise to smooth prices."""
    out = {}
    for col in prices.columns:
        kf = KalmanFilter1D(Q=Q, R=R)
        out[col] = kf.filter_series(prices[col])
    return pd.DataFrame(out)


def kalman_dynamic_hedge(
    prices: pd.DataFrame,
    pair: tuple[str, str],
    delta: float = 1e-4,
) -> dict:
    """
    Full pair analysis with Kalman dynamic hedge ratio.
    Returns dict with alpha, beta, spread, z-score series.
    """
    a, b = pair
    log_y = np.log(prices[a])
    log_x = np.log(prices[b])
    kf = KalmanHedgeRatio(delta=delta)
    alpha_s, beta_s, spread_s = kf.filter_pair(log_y, log_x)
    window = 20
    spread_z = (
        (spread_s - spread_s.rolling(window).mean())
        / spread_s.rolling(window).std()
    )
    return {
        "alpha": alpha_s,
        "beta": beta_s,
        "spread": spread_s,
        "spread_z": spread_z,
        "pair": (a, b),
    }
