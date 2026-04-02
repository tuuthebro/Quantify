from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import Depends
import pandas as pd

from app.data.ingestion import fetch_universe
from app.research.signals import SIGNAL_REGISTRY, combined_alpha
from app.backtest.engine import run_backtest, walk_forward_backtest
from app.core.database import get_db, Experiment
from app.core.config import settings

router = APIRouter()


class BacktestRequest(BaseModel):
    name: str
    description: Optional[str] = None
    strategy_type: str = "momentum"
    tickers: Optional[list[str]] = None
    start: str = settings.default_start
    end: Optional[str] = None
    mode: str = "long_short"          # or "long_only"
    max_position: float = 0.10
    tc_bps: float = settings.transaction_cost_bps
    slippage_bps: float = settings.slippage_bps
    rebalance_freq: str = "D"
    walk_forward: bool = False
    params: dict = {}


def _series_to_records(s: pd.Series) -> list[dict]:
    return [{"date": str(d.date()), "value": round(float(v), 6)} for d, v in s.items()]


@router.post("/run")
def run_backtest_endpoint(req: BacktestRequest, db: Session = Depends(get_db)):
    tickers = req.tickers or settings.default_universe
    try:
        prices = fetch_universe(tickers, start=req.start, end=req.end)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data fetch failed: {e}")

    try:
        if req.strategy_type == "combined":
            signal = combined_alpha(prices, weights=req.params.get("weights"))
        elif req.strategy_type in SIGNAL_REGISTRY:
            signal = SIGNAL_REGISTRY[req.strategy_type](prices).ranked
        else:
            raise HTTPException(status_code=400, detail=f"Unknown strategy: {req.strategy_type}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Signal computation failed: {e}")

    try:
        if req.walk_forward:
            result = walk_forward_backtest(
                prices, signal,
                strategy_name=req.name,
                mode=req.mode,
                max_position=req.max_position,
            )
        else:
            result = run_backtest(
                prices, signal,
                strategy_name=req.name,
                mode=req.mode,
                max_position=req.max_position,
                tc_bps=req.tc_bps,
                slippage_bps=req.slippage_bps,
                rebalance_freq=req.rebalance_freq,
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backtest failed: {e}")

    # persist experiment
    exp = db.query(Experiment).filter(Experiment.name == req.name).first()
    if not exp:
        exp = Experiment(
            name=req.name,
            description=req.description,
            strategy_type=req.strategy_type,
            params=req.params,
            universe=tickers,
            start_date=req.start,
            end_date=req.end or "",
        )
        db.add(exp)
    exp.results = result.stats
    db.commit()

    return {
        "name": req.name,
        "stats": result.stats,
        "metadata": result.metadata,
        "returns": _series_to_records(result.returns),
        "cumulative": _series_to_records(result.cumulative),
        "drawdown": _series_to_records(result.drawdown),
        "turnover": _series_to_records(result.turnover),
    }


@router.get("/experiments")
def list_experiments(db: Session = Depends(get_db)):
    exps = db.query(Experiment).order_by(Experiment.created_at.desc()).all()
    return {
        "experiments": [
            {
                "id": e.id,
                "name": e.name,
                "description": e.description,
                "strategy_type": e.strategy_type,
                "created_at": str(e.created_at),
                "stats": e.results,
            }
            for e in exps
        ]
    }


@router.get("/experiments/{exp_id}")
def get_experiment(exp_id: int, db: Session = Depends(get_db)):
    exp = db.query(Experiment).filter(Experiment.id == exp_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return {
        "id": exp.id,
        "name": exp.name,
        "description": exp.description,
        "strategy_type": exp.strategy_type,
        "params": exp.params,
        "universe": exp.universe,
        "start_date": exp.start_date,
        "end_date": exp.end_date,
        "created_at": str(exp.created_at),
        "stats": exp.results,
    }


@router.delete("/experiments/{exp_id}")
def delete_experiment(exp_id: int, db: Session = Depends(get_db)):
    exp = db.query(Experiment).filter(Experiment.id == exp_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    db.delete(exp)
    db.commit()
    return {"deleted": exp_id}
