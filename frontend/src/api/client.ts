import axios from "axios";

const BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

export const api = axios.create({ baseURL: BASE });

// ── Data ────────────────────────────────────────────────────────────────────

export const fetchPrices = (ticker: string, limit = 252) =>
  api.get(`/api/data/prices/${ticker}`, { params: { limit } }).then((r) => r.data);

export const fetchMultiPrices = (tickers: string[], limit = 252) =>
  api.get("/api/data/multi-prices", { params: { tickers: tickers.join(","), limit } }).then((r) => r.data);

export const fetchUniverse = () =>
  api.get("/api/data/universe").then((r) => r.data);

export const fetchData = (tickers: string[], start?: string) =>
  api.post("/api/data/fetch", { tickers, start }).then((r) => r.data);

// ── Signals ─────────────────────────────────────────────────────────────────

export const getSignalTypes = () =>
  api.get("/api/signals/types").then((r) => r.data);

export const computeSignal = (payload: {
  tickers?: string[];
  signal_type: string;
  start?: string;
  top_n?: number;
  params?: Record<string, unknown>;
}) => api.post("/api/signals/compute", payload).then((r) => r.data);

export const getSignalSnapshot = (tickers?: string[]) =>
  api.get("/api/signals/snapshot", {
    params: tickers ? { tickers: tickers.join(",") } : undefined,
  }).then((r) => r.data);

export const rankByIC = (tickers?: string[]) =>
  api.get("/api/signals/rank-by-ic", {
    params: tickers ? { tickers: tickers.join(",") } : undefined,
  }).then((r) => r.data);

export const getRegime = () =>
  api.get("/api/signals/regime").then((r) => r.data);

// ── Backtest ─────────────────────────────────────────────────────────────────

export const runBacktest = (payload: {
  name: string;
  strategy_type: string;
  tickers?: string[];
  start?: string;
  mode?: string;
  tc_bps?: number;
  slippage_bps?: number;
  walk_forward?: boolean;
}) => api.post("/api/backtest/run", payload).then((r) => r.data);

export const listExperiments = () =>
  api.get("/api/backtest/experiments").then((r) => r.data);

export const deleteExperiment = (id: number) =>
  api.delete(`/api/backtest/experiments/${id}`).then((r) => r.data);

// ── Models ───────────────────────────────────────────────────────────────────

export const trainModel = (payload: {
  tickers?: string[];
  start?: string;
  horizon?: number;
  model_type?: string;
}) => api.post("/api/models/train", payload).then((r) => r.data);

export const kalmanPair = (ticker_a: string, ticker_b: string, start?: string) =>
  api.post("/api/models/kalman/pair", { ticker_a, ticker_b, start }).then((r) => r.data);

export const getFactorModel = (tickers?: string[], n_factors = 5) =>
  api.get("/api/models/factor", {
    params: { tickers: tickers?.join(","), n_factors },
  }).then((r) => r.data);
