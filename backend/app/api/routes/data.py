from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
import pandas as pd

from app.data.ingestion import fetch_ticker, fetch_universe, compute_returns
from app.data.storage import list_cached
from app.core.config import settings

router = APIRouter()


class FetchRequest(BaseModel):
    tickers: list[str]
    start: str = settings.default_start
    end: Optional[str] = None
    force_refresh: bool = False


@router.get("/universe")
def get_default_universe():
    return {"tickers": settings.default_universe}


@router.get("/cached")
def get_cached_tickers():
    return {"tickers": list_cached("prices")}


@router.post("/fetch")
def fetch_data(req: FetchRequest):
    """Download price data for specified tickers and cache locally."""
    results = {}
    errors = {}
    for t in req.tickers:
        try:
            df = fetch_ticker(t, start=req.start, end=req.end, force_refresh=req.force_refresh)
            results[t] = {
                "rows": len(df),
                "start": str(df.index[0].date()),
                "end": str(df.index[-1].date()),
            }
        except Exception as e:
            errors[t] = str(e)
    return {"fetched": results, "errors": errors}


@router.get("/prices/{ticker}")
def get_prices(
    ticker: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
    limit: int = Query(default=252, le=2000),
):
    try:
        df = fetch_ticker(
            ticker,
            start=start or settings.default_start,
            end=end,
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

    if start:
        df = df[df.index >= pd.Timestamp(start)]
    if end:
        df = df[df.index <= pd.Timestamp(end)]
    df = df.tail(limit)
    return {
        "ticker": ticker.upper(),
        "data": [
            {
                "date": str(row.name.date()),
                "open": round(row.open, 4),
                "high": round(row.high, 4),
                "low":  round(row.low,  4),
                "close": round(row.close, 4),
                "volume": int(row.volume),
            }
            for _, row in df.iterrows()
        ],
    }


@router.get("/returns/{ticker}")
def get_returns(
    ticker: str,
    start: Optional[str] = None,
    limit: int = Query(default=252, le=2000),
):
    try:
        df = fetch_ticker(ticker, start=start or settings.default_start)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    import numpy as np
    ret = np.log(df["close"] / df["close"].shift(1)).dropna().tail(limit)
    return {
        "ticker": ticker.upper(),
        "data": [{"date": str(d.date()), "return": round(float(v), 6)} for d, v in ret.items()],
    }


@router.get("/multi-prices")
def get_multi_prices(
    tickers: str = Query(..., description="Comma-separated tickers"),
    start: Optional[str] = None,
    limit: int = Query(default=252, le=2000),
):
    ticker_list = [t.strip().upper() for t in tickers.split(",")]
    prices = fetch_universe(ticker_list, start=start or settings.default_start)
    prices = prices.tail(limit)
    return {
        "tickers": ticker_list,
        "dates": [str(d.date()) for d in prices.index],
        "prices": {col: [round(float(v), 4) for v in prices[col].fillna("null")] for col in prices.columns},
    }
