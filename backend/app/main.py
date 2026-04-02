from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.database import init_db
from app.core.config import settings
from app.api.routes import data, signals, backtest, models


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Quant Alpha Research Engine – signals, backtests, ML forecasts",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(data.router,     prefix="/api/data",     tags=["data"])
app.include_router(signals.router,  prefix="/api/signals",  tags=["signals"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["backtest"])
app.include_router(models.router,   prefix="/api/models",   tags=["models"])


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
