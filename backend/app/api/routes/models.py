from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional

from app.data.ingestion import fetch_universe
from app.models.kalman import kalman_dynamic_hedge, kalman_smooth_prices
from app.models.factor import fit_pca_factor_model
from app.models.ml import train_xgboost, train_ridge
from app.core.config import settings

router = APIRouter()


class MLTrainRequest(BaseModel):
    tickers: Optional[list[str]] = None
    start: str = settings.default_start
    end: Optional[str] = None
    horizon: int = 5
    model_type: str = "xgboost"   # or "ridge"


class KalmanPairRequest(BaseModel):
    ticker_a: str
    ticker_b: str
    start: str = settings.default_start
    delta: float = 1e-4


@router.post("/train")
def train_model(req: MLTrainRequest):
    """Train ML forecasting model and return IC stats."""
    tickers = req.tickers or settings.default_universe
    try:
        prices = fetch_universe(tickers, start=req.start, end=req.end)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    try:
        if req.model_type == "xgboost":
            result = train_xgboost(prices, horizon=req.horizon)
        else:
            result = train_ridge(prices, horizon=req.horizon)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {e}")

    # latest predictions
    latest_preds = result.predictions.iloc[-1].dropna().sort_values(ascending=False)

    return {
        "model_type": result.model_type,
        "mean_ic": round(result.mean_ic, 4),
        "ic_series": [
            {"date": str(d.date()), "ic": round(float(v), 4)}
            for d, v in result.ic_series.items()
        ],
        "feature_importance": {
            k: round(float(v), 4)
            for k, v in sorted(result.feature_importance.items(), key=lambda x: -x[1])
        },
        "top_longs": [{"ticker": k, "score": round(float(v), 4)} for k, v in latest_preds.head(5).items()],
        "top_shorts": [{"ticker": k, "score": round(float(v), 4)} for k, v in latest_preds.tail(5).iloc[::-1].items()],
    }


@router.post("/kalman/pair")
def kalman_pair(req: KalmanPairRequest):
    """Dynamic hedge ratio estimation with Kalman filter for a pair."""
    tickers = [req.ticker_a, req.ticker_b]
    try:
        prices = fetch_universe(tickers, start=req.start)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    try:
        res = kalman_dynamic_hedge(prices, (req.ticker_a, req.ticker_b), delta=req.delta)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    tail = 252
    return {
        "pair": (req.ticker_a, req.ticker_b),
        "current_beta": round(float(res["beta"].iloc[-1]), 4),
        "current_z": round(float(res["spread_z"].iloc[-1]), 4),
        "signal": "long_a_short_b" if res["spread_z"].iloc[-1] < -1.5 else
                  "short_a_long_b" if res["spread_z"].iloc[-1] > 1.5 else "neutral",
        "beta_series": [
            {"date": str(d.date()), "beta": round(float(v), 4)}
            for d, v in res["beta"].tail(tail).items()
        ],
        "spread_z_series": [
            {"date": str(d.date()), "z": round(float(v), 4)}
            for d, v in res["spread_z"].tail(tail).items()
        ],
    }


@router.get("/factor")
def factor_model(
    tickers: Optional[str] = Query(None),
    start: str = Query(settings.default_start),
    n_factors: int = Query(5, ge=1, le=15),
):
    """PCA factor model – returns loadings and explained variance."""
    import numpy as np
    ticker_list = [t.strip().upper() for t in tickers.split(",")] if tickers else settings.default_universe
    try:
        prices = fetch_universe(ticker_list, start=start)
        import numpy as np2
        returns = np2.log(prices / prices.shift(1)).dropna()
        result = fit_pca_factor_model(returns, n_factors)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "n_factors": n_factors,
        "explained_variance": [round(float(v), 4) for v in result.explained_variance],
        "cumulative_explained": round(float(result.explained_variance.sum()), 4),
        "loadings": result.loadings.round(4).to_dict(orient="index"),
        "latest_factor_returns": {
            col: round(float(result.factor_returns[col].iloc[-1]), 4)
            for col in result.factor_returns.columns
        },
    }
