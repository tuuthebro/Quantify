# Quantify – Quant Alpha Research Engine

A full-stack platform for quantitative alpha research: signal generation, backtesting, factor modelling, Kalman filters, and ML forecasting.

## Architecture

```
Quantify/
├── backend/                  # FastAPI Python backend
│   └── app/
│       ├── core/             # Config, database models
│       ├── data/             # Market data ingestion (yfinance) + caching
│       ├── research/         # Features, signals, regime detection
│       ├── models/           # Kalman filter, PCA factor model, XGBoost/Ridge
│       ├── backtest/         # Vectorised backtest engine + metrics
│       └── api/routes/       # REST endpoints
└── frontend/                 # React + TypeScript dashboard
    └── src/
        ├── components/       # Dashboard, PnLChart, SignalTable, StatsCard…
        ├── api/              # Axios client
        └── types/            # Shared TypeScript types
```

## Features

| Layer | What it does |
|---|---|
| **Data** | Downloads OHLCV via yfinance, caches Parquet locally |
| **Signals** | Momentum (12-1m), mean reversion (Bollinger), RSI contrarian, MACD trend, low-vol factor |
| **Regime** | Rule-based Bull / Bear / High-Vol classification |
| **Kalman** | Dynamic hedge ratio for pairs; noise-smoothed prices |
| **Factor** | PCA factor model with Ledoit-Wolf covariance shrinkage |
| **ML** | Walk-forward XGBoost / Ridge regressor on a 7-feature matrix |
| **Backtest** | Vectorised engine with transaction costs, slippage, turnover |
| **Metrics** | Sharpe, Sortino, Calmar, max drawdown, IR, alpha, hit-rate |
| **UI** | Dark-mode React dashboard with Recharts PnL / drawdown charts |

## Quick Start

### Docker Compose (recommended)
```bash
docker-compose up --build
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
```

### Local development
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm start
```

## API Overview

| Method | Path | Description |
|---|---|---|
| GET | `/api/data/universe` | Default ticker universe |
| POST | `/api/data/fetch` | Download & cache price data |
| GET | `/api/data/prices/{ticker}` | OHLCV for one ticker |
| GET | `/api/signals/types` | Available signal types |
| POST | `/api/signals/compute` | Compute a named signal |
| GET | `/api/signals/rank-by-ic` | Rank signals by IC vs forward returns |
| GET | `/api/signals/regime` | Current market regime + history |
| POST | `/api/backtest/run` | Run / walk-forward backtest |
| GET | `/api/backtest/experiments` | List saved experiments |
| POST | `/api/models/train` | Train XGBoost / Ridge forecaster |
| POST | `/api/models/kalman/pair` | Kalman dynamic hedge for a pair |
| GET | `/api/models/factor` | PCA factor model loadings |

## Configuration

Create `backend/.env` to override defaults:

```env
DATA_DIR=/path/to/data
TRANSACTION_COST_BPS=5.0
SLIPPAGE_BPS=2.0
DEFAULT_START=2018-01-01
```

## Default Universe

SPY QQQ AAPL MSFT GOOGL AMZN NVDA META JPM GS BAC XOM CVX JNJ UNH PG KO
