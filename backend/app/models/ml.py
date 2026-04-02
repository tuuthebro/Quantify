"""
ML forecasting models: XGBoost + simple neural net.
Train on the feature matrix, predict next-period cross-sectional returns.
"""
from __future__ import annotations

import warnings
import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional

warnings.filterwarnings("ignore")

try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False

from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_squared_error

from app.research.features import build_feature_matrix


@dataclass
class ModelResult:
    model_type: str
    feature_importance: dict
    ic_series: pd.Series
    mean_ic: float
    predictions: pd.DataFrame   # dates x tickers


def _forward_returns(prices: pd.DataFrame, horizon: int = 5) -> pd.DataFrame:
    return np.log(prices.shift(-horizon) / prices)


# ── Walk-forward training ─────────────────────────────────────────────────────

def train_xgboost(
    prices: pd.DataFrame,
    horizon: int = 5,
    train_window: int = 252,
    n_splits: int = 5,
    xgb_params: Optional[dict] = None,
) -> ModelResult:
    """
    Walk-forward XGBoost regressor.
    Target: forward cross-sectional rank return (next `horizon` days).
    """
    if not XGB_AVAILABLE:
        return train_ridge(prices, horizon, train_window)

    feat_df = build_feature_matrix(prices)
    fwd = _forward_returns(prices, horizon)
    fwd_long = fwd.stack().rename("target")
    fwd_long.index.names = ["date", "ticker"]

    data = feat_df.join(fwd_long).dropna()
    feature_cols = [c for c in data.columns if c != "target"]

    params = {
        "n_estimators": 200,
        "max_depth": 4,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "objective": "reg:squarederror",
        "verbosity": 0,
    }
    if xgb_params:
        params.update(xgb_params)

    dates = data.index.get_level_values("date").unique().sort_values()
    tscv = TimeSeriesSplit(n_splits=n_splits)
    all_preds: list[pd.Series] = []
    importances: list[np.ndarray] = []

    idx_arr = np.arange(len(dates))
    for train_idx, test_idx in tscv.split(idx_arr):
        train_dates = dates[train_idx[-train_window:]] if len(train_idx) > train_window else dates[train_idx]
        test_dates  = dates[test_idx]

        train_data = data.loc[data.index.get_level_values("date").isin(train_dates)]
        test_data  = data.loc[data.index.get_level_values("date").isin(test_dates)]

        X_train = train_data[feature_cols].values
        y_train = train_data["target"].values
        X_test  = test_data[feature_cols].values

        model = xgb.XGBRegressor(**params)
        model.fit(X_train, y_train)
        preds = pd.Series(model.predict(X_test), index=test_data.index)
        all_preds.append(preds)
        importances.append(model.feature_importances_)

    pred_series = pd.concat(all_preds)
    pred_wide = pred_series.unstack(level="ticker")

    mean_imp = np.mean(importances, axis=0)
    feat_imp = dict(zip(feature_cols, mean_imp.tolist()))

    # IC
    fwd_wide = fwd.reindex(pred_wide.index)
    ic_series = pred_wide.corrwith(fwd_wide, axis=1).dropna()

    return ModelResult(
        model_type="xgboost",
        feature_importance=feat_imp,
        ic_series=ic_series,
        mean_ic=float(ic_series.mean()),
        predictions=pred_wide,
    )


def train_ridge(
    prices: pd.DataFrame,
    horizon: int = 5,
    train_window: int = 252,
    alpha: float = 1.0,
) -> ModelResult:
    """Simpler Ridge fallback when XGBoost is not available."""
    feat_df = build_feature_matrix(prices)
    fwd = _forward_returns(prices, horizon)
    fwd_long = fwd.stack().rename("target")
    fwd_long.index.names = ["date", "ticker"]

    data = feat_df.join(fwd_long).dropna()
    feature_cols = [c for c in data.columns if c != "target"]
    dates = data.index.get_level_values("date").unique().sort_values()

    all_preds: list[pd.Series] = []
    n_splits = 5
    tscv = TimeSeriesSplit(n_splits=n_splits)
    idx_arr = np.arange(len(dates))

    for train_idx, test_idx in tscv.split(idx_arr):
        train_dates = dates[train_idx[-train_window:]]
        test_dates  = dates[test_idx]

        train_data = data.loc[data.index.get_level_values("date").isin(train_dates)]
        test_data  = data.loc[data.index.get_level_values("date").isin(test_dates)]

        scaler = StandardScaler()
        X_train = scaler.fit_transform(train_data[feature_cols].values)
        X_test  = scaler.transform(test_data[feature_cols].values)
        y_train = train_data["target"].values

        model = Ridge(alpha=alpha)
        model.fit(X_train, y_train)
        preds = pd.Series(model.predict(X_test), index=test_data.index)
        all_preds.append(preds)

    pred_series = pd.concat(all_preds)
    pred_wide = pred_series.unstack(level="ticker")
    fwd_wide = fwd.reindex(pred_wide.index)
    ic_series = pred_wide.corrwith(fwd_wide, axis=1).dropna()

    feat_imp = {f: float(abs(v)) for f, v in zip(feature_cols, model.coef_)}

    return ModelResult(
        model_type="ridge",
        feature_importance=feat_imp,
        ic_series=ic_series,
        mean_ic=float(ic_series.mean()),
        predictions=pred_wide,
    )
