import React, { useState, useEffect, useCallback } from "react";
import {
  computeSignal, runBacktest, getRegime,
  rankByIC, getSignalSnapshot,
} from "../api/client";
import {
  BacktestResult, Experiment, ICRanking, SignalScore,
} from "../types";
import { PnLChart } from "./PnLChart";
import { DrawdownChart } from "./DrawdownChart";
import { SignalTable } from "./SignalTable";
import { StatsCard } from "./StatsCard";
import { ExperimentPanel } from "./ExperimentPanel";

type Tab = "signals" | "backtest" | "experiments" | "models";

const SIGNAL_TYPES = [
  "momentum", "mean_reversion", "rsi_contrarian", "macd_trend",
  "low_volatility", "combined",
];

const STRATEGY_TYPES = [
  "momentum", "mean_reversion", "rsi_contrarian", "macd_trend",
  "low_volatility", "combined",
];

export const Dashboard: React.FC = () => {
  const [tab, setTab] = useState<Tab>("signals");

  // signals state
  const [signalType, setSignalType] = useState("momentum");
  const [signalData, setSignalData] = useState<{ longs: SignalScore[]; shorts: SignalScore[]; date: string } | null>(null);
  const [signalLoading, setSignalLoading] = useState(false);
  const [icRankings, setIcRankings] = useState<ICRanking[]>([]);
  const [regime, setRegime] = useState<{ current: string } | null>(null);

  // backtest state
  const [btName, setBtName] = useState("my_strategy");
  const [btStrategy, setBtStrategy] = useState("momentum");
  const [btMode, setBtMode] = useState("long_short");
  const [btWalkFwd, setBtWalkFwd] = useState(false);
  const [btResult, setBtResult] = useState<BacktestResult | null>(null);
  const [btLoading, setBtLoading] = useState(false);
  const [btError, setBtError] = useState("");

  const loadSignal = useCallback(async () => {
    setSignalLoading(true);
    try {
      const data = await computeSignal({ signal_type: signalType, top_n: 8 });
      setSignalData({ longs: data.longs, shorts: data.shorts, date: data.date });
    } catch (e: any) {
      console.error(e);
    } finally {
      setSignalLoading(false);
    }
  }, [signalType]);

  useEffect(() => {
    if (tab === "signals") {
      loadSignal();
      getRegime().then((d) => setRegime(d.summary)).catch(console.error);
      rankByIC().then((d) => setIcRankings(d.rankings)).catch(console.error);
    }
  }, [tab, loadSignal]);

  const handleRunBacktest = async () => {
    setBtLoading(true);
    setBtError("");
    try {
      const result = await runBacktest({
        name: btName || `bt_${Date.now()}`,
        strategy_type: btStrategy,
        mode: btMode,
        walk_forward: btWalkFwd,
      });
      setBtResult(result);
    } catch (e: any) {
      setBtError(e?.response?.data?.detail || "Backtest failed");
    } finally {
      setBtLoading(false);
    }
  };

  const handleSelectExperiment = (exp: Experiment) => {
    if (exp.stats) {
      setBtResult({
        name: exp.name,
        stats: exp.stats,
        metadata: {},
        returns: [],
        cumulative: [],
        drawdown: [],
        turnover: [],
      });
      setTab("backtest");
    }
  };

  const regimeColor: Record<string, string> = {
    bull: "#22c55e", bear: "#ef4444", high_vol: "#f59e0b", neutral: "#6b7280",
  };

  return (
    <div className="dashboard">
      <header className="header">
        <div className="header-brand">
          <span className="brand-icon">⚡</span>
          <span className="brand-name">Quantify</span>
          <span className="brand-sub">Alpha Research Engine</span>
        </div>
        {regime && (
          <div className="regime-pill" style={{ borderColor: regimeColor[regime.current] ?? "#6b7280" }}>
            <span style={{ color: regimeColor[regime.current] ?? "#e5e7eb" }}>
              ● {regime.current.replace("_", " ").toUpperCase()}
            </span>
          </div>
        )}
      </header>

      <nav className="tab-nav">
        {(["signals", "backtest", "experiments", "models"] as Tab[]).map((t) => (
          <button key={t} className={`tab-btn ${tab === t ? "active" : ""}`} onClick={() => setTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </nav>

      <main className="main-content">
        {/* ── SIGNALS TAB ── */}
        {tab === "signals" && (
          <div className="tab-content">
            <div className="section-row">
              <div className="section flex-2">
                <div className="section-header">
                  <h2>Signal Explorer</h2>
                  <div className="controls-row">
                    <select
                      className="select"
                      value={signalType}
                      onChange={(e) => setSignalType(e.target.value)}
                    >
                      {SIGNAL_TYPES.map((s) => (
                        <option key={s} value={s}>{s.replace("_", " ")}</option>
                      ))}
                    </select>
                    <button className="btn-primary" onClick={loadSignal} disabled={signalLoading}>
                      {signalLoading ? "Computing…" : "Compute"}
                    </button>
                  </div>
                </div>
                {signalData ? (
                  <SignalTable
                    longs={signalData.longs}
                    shorts={signalData.shorts}
                    signalType={signalType}
                    date={signalData.date}
                    loading={signalLoading}
                  />
                ) : (
                  <div className="loading">Select a signal and click Compute</div>
                )}
              </div>

              <div className="section flex-1">
                <h2>Signal IC Rankings</h2>
                {icRankings.length > 0 ? (
                  <table className="ic-table">
                    <thead>
                      <tr><th>Signal</th><th>Mean IC</th><th>IR</th><th>Win%</th></tr>
                    </thead>
                    <tbody>
                      {icRankings.map((r) => (
                        <tr key={r.signal}>
                          <td className="signal-name">{r.signal.replace("_", " ")}</td>
                          <td className={`mono ${r.mean_ic > 0 ? "pos" : "neg"}`}>{r.mean_ic.toFixed(3)}</td>
                          <td className={`mono ${r.ir > 0 ? "pos" : "neg"}`}>{r.ir.toFixed(2)}</td>
                          <td className="mono">{(r.pct_positive * 100).toFixed(0)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <div className="loading small">Loading IC rankings…</div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* ── BACKTEST TAB ── */}
        {tab === "backtest" && (
          <div className="tab-content">
            <div className="section">
              <h2>Backtest Configuration</h2>
              <div className="form-row">
                <label>
                  <span>Name</span>
                  <input className="input" value={btName} onChange={(e) => setBtName(e.target.value)} placeholder="strategy_name" />
                </label>
                <label>
                  <span>Strategy</span>
                  <select className="select" value={btStrategy} onChange={(e) => setBtStrategy(e.target.value)}>
                    {STRATEGY_TYPES.map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
                  </select>
                </label>
                <label>
                  <span>Mode</span>
                  <select className="select" value={btMode} onChange={(e) => setBtMode(e.target.value)}>
                    <option value="long_short">Long / Short</option>
                    <option value="long_only">Long Only</option>
                  </select>
                </label>
                <label className="checkbox-label">
                  <input type="checkbox" checked={btWalkFwd} onChange={(e) => setBtWalkFwd(e.target.checked)} />
                  Walk-forward
                </label>
                <button className="btn-primary" onClick={handleRunBacktest} disabled={btLoading}>
                  {btLoading ? "Running…" : "Run Backtest"}
                </button>
              </div>
              {btError && <div className="error-msg">{btError}</div>}
            </div>

            {btResult && (
              <>
                <StatsCard stats={btResult.stats} title={btResult.name} />
                <div className="charts-row">
                  {btResult.cumulative.length > 0 && (
                    <div className="chart-wrapper flex-2">
                      <PnLChart
                        data={btResult.cumulative}
                        title="Cumulative Return"
                        formatY={(v) => `${((v - 1) * 100).toFixed(1)}%`}
                      />
                    </div>
                  )}
                  {btResult.drawdown.length > 0 && (
                    <div className="chart-wrapper flex-1">
                      <DrawdownChart data={btResult.drawdown} />
                    </div>
                  )}
                </div>
                {btResult.returns.length > 0 && (
                  <PnLChart
                    data={btResult.returns}
                    title="Daily Returns"
                    color="#10b981"
                    height={200}
                    formatY={(v) => `${(v * 100).toFixed(2)}%`}
                  />
                )}
              </>
            )}
          </div>
        )}

        {/* ── EXPERIMENTS TAB ── */}
        {tab === "experiments" && (
          <div className="tab-content">
            <ExperimentPanel onSelect={handleSelectExperiment} />
          </div>
        )}

        {/* ── MODELS TAB ── */}
        {tab === "models" && (
          <div className="tab-content">
            <ModelPanel />
          </div>
        )}
      </main>
    </div>
  );
};

// ── Inline ModelPanel ─────────────────────────────────────────────────────────

const ModelPanel: React.FC = () => {
  const [modelType, setModelType] = useState("ridge");
  const [horizon, setHorizon] = useState(5);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Kalman pair
  const [pairA, setPairA] = useState("JPM");
  const [pairB, setPairB] = useState("GS");
  const [kalmanResult, setKalmanResult] = useState<any>(null);
  const [kalmanLoading, setKalmanLoading] = useState(false);

  const { trainModel, kalmanPair } = require("../api/client");

  const handleTrain = async () => {
    setLoading(true); setError("");
    try {
      const r = await trainModel({ model_type: modelType, horizon });
      setResult(r);
    } catch (e: any) {
      setError(e?.response?.data?.detail || "Training failed");
    } finally {
      setLoading(false);
    }
  };

  const handleKalman = async () => {
    setKalmanLoading(true);
    try {
      const r = await kalmanPair(pairA, pairB);
      setKalmanResult(r);
    } catch (e: any) {
      console.error(e);
    } finally {
      setKalmanLoading(false);
    }
  };

  return (
    <div>
      <div className="section">
        <h2>ML Forecaster</h2>
        <div className="form-row">
          <label>
            <span>Model</span>
            <select className="select" value={modelType} onChange={(e) => setModelType(e.target.value)}>
              <option value="xgboost">XGBoost</option>
              <option value="ridge">Ridge (fallback)</option>
            </select>
          </label>
          <label>
            <span>Horizon (days)</span>
            <input className="input small" type="number" value={horizon} min={1} max={63}
              onChange={(e) => setHorizon(+e.target.value)} />
          </label>
          <button className="btn-primary" onClick={handleTrain} disabled={loading}>
            {loading ? "Training…" : "Train"}
          </button>
        </div>
        {error && <div className="error-msg">{error}</div>}
        {result && (
          <div className="model-result">
            <div className="stat-row">
              <span>Model: <strong>{result.model_type}</strong></span>
              <span>Mean IC: <strong className={result.mean_ic > 0 ? "pos" : "neg"}>{result.mean_ic}</strong></span>
            </div>
            <div className="two-col">
              <div>
                <h4>Top Longs</h4>
                {result.top_longs?.map((s: any) => (
                  <div key={s.ticker} className="ticker-row">
                    <span className="ticker">{s.ticker}</span>
                    <span className="score pos">+{s.score.toFixed(3)}</span>
                  </div>
                ))}
              </div>
              <div>
                <h4>Top Shorts</h4>
                {result.top_shorts?.map((s: any) => (
                  <div key={s.ticker} className="ticker-row">
                    <span className="ticker">{s.ticker}</span>
                    <span className="score neg">{s.score.toFixed(3)}</span>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h4>Feature Importance</h4>
              <div className="feat-imp">
                {Object.entries(result.feature_importance || {}).slice(0, 8).map(([k, v]: any) => (
                  <div key={k} className="feat-row">
                    <span className="feat-name">{k}</span>
                    <div className="feat-bar-bg">
                      <div className="feat-bar" style={{ width: `${Math.min(v * 200, 100)}%` }} />
                    </div>
                    <span className="feat-val">{v.toFixed(3)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="section">
        <h2>Kalman Pair Trader</h2>
        <div className="form-row">
          <label><span>Ticker A</span>
            <input className="input small" value={pairA} onChange={(e) => setPairA(e.target.value.toUpperCase())} />
          </label>
          <label><span>Ticker B</span>
            <input className="input small" value={pairB} onChange={(e) => setPairB(e.target.value.toUpperCase())} />
          </label>
          <button className="btn-primary" onClick={handleKalman} disabled={kalmanLoading}>
            {kalmanLoading ? "Computing…" : "Analyse Pair"}
          </button>
        </div>
        {kalmanResult && (
          <div className="kalman-result">
            <div className="stat-row">
              <span>Hedge Beta: <strong>{kalmanResult.current_beta}</strong></span>
              <span>Spread Z: <strong className={Math.abs(kalmanResult.current_z) > 1.5 ? (kalmanResult.current_z > 0 ? "neg" : "pos") : ""}>{kalmanResult.current_z}</strong></span>
              <span className={`signal-badge ${kalmanResult.signal}`}>{kalmanResult.signal.replace(/_/g, " ")}</span>
            </div>
            <PnLChart
              data={kalmanResult.spread_z_series?.map((d: any) => ({ date: d.date, value: d.z }))}
              title="Spread Z-Score"
              color="#a855f7"
              height={200}
              formatY={(v) => v.toFixed(2)}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
