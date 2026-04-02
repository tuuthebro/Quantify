from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
import pandas as pd

from app.data.ingestion import fetch_universe
from app.research.signals import (
    SIGNAL_REGISTRY, combined_alpha, rank_signals_by_edge,
    momentum_signal, mean_reversion_signal,
)
from app.research.regime import rolling_regime, regime_summary, regime_adjusted_signal
from app.core.config import settings

router = APIRouter()


class SignalRequest(BaseModel):
    tickers: Optional[list[str]] = None
    signal_type: str = "momentum"   # or "combined"
    start: str = settings.default_start
    end: Optional[str] = None
    params: dict = {}
    top_n: int = 10


@router.get("/types")
def get_signal_types():
    return {"signals": list(SIGNAL_REGISTRY.keys()) + ["combined"]}


@router.post("/compute")
def compute_signal(req: SignalRequest):
    """Compute a named signal for the given universe."""
    tickers = req.tickers or settings.default_universe
    try:
        prices = fetch_universe(tickers, start=req.start, end=req.end)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data fetch failed: {e}")

    try:
        if req.signal_type == "combined":
            sig_df = combined_alpha(prices, weights=req.params.get("weights"))
            latest = sig_df.iloc[-1].dropna().sort_values(ascending=False)
        elif req.signal_type in SIGNAL_REGISTRY:
            result = SIGNAL_REGISTRY[req.signal_type](prices)
            latest = result.ranked.iloc[-1].dropna().sort_values(ascending=False)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown signal: {req.signal_type}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    top = latest.head(req.top_n)
    bottom = latest.tail(req.top_n)
    return {
        "signal_type": req.signal_type,
        "date": str(prices.index[-1].date()),
        "longs": [{"ticker": k, "score": round(float(v), 4)} for k, v in top.items()],
        "shorts": [{"ticker": k, "score": round(float(v), 4)} for k, v in bottom.iloc[::-1].items()],
        "all_scores": {k: round(float(v), 4) for k, v in latest.items()},
    }


@router.get("/rank-by-ic")
def rank_by_ic(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
    start: str = Query(settings.default_start),
    forward_window: int = Query(21),
):
    """Rank all signals by Information Coefficient."""
    ticker_list = [t.strip().upper() for t in tickers.split(",")] if tickers else settings.default_universe
    try:
        prices = fetch_universe(ticker_list, start=start)
        ic_df = rank_signals_by_edge(prices, forward_window)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"rankings": ic_df.to_dict(orient="records")}


@router.get("/regime")
def get_regime(
    tickers: Optional[str] = Query(None),
    start: str = Query(settings.default_start),
):
    ticker_list = [t.strip().upper() for t in tickers.split(",")] if tickers else settings.default_universe
    try:
        prices = fetch_universe(ticker_list, start=start)
        regime = rolling_regime(prices)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    summary = regime_summary(regime)
    regime_ts = [{"date": str(d.date()), "regime": str(v)} for d, v in regime.items()]
    return {"summary": summary, "timeseries": regime_ts[-252:]}


@router.get("/snapshot")
def signal_snapshot(
    tickers: Optional[str] = Query(None),
    start: str = Query(settings.default_start),
):
    """Return current signal scores for all signal types for the latest date."""
    ticker_list = [t.strip().upper() for t in tickers.split(",")] if tickers else settings.default_universe
    try:
        prices = fetch_universe(ticker_list, start=start)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    snapshot = {}
    for name, fn in SIGNAL_REGISTRY.items():
        try:
            result = fn(prices)
            latest = result.ranked.iloc[-1].dropna()
            snapshot[name] = {k: round(float(v), 4) for k, v in latest.items()}
        except Exception:
            snapshot[name] = {}

    date = str(prices.index[-1].date())
    return {"date": date, "signals": snapshot, "tickers": ticker_list}
