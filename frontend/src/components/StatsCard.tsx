import React from "react";
import { BacktestStats } from "../types";

interface Props {
  stats: BacktestStats;
  title?: string;
}

const pct = (v?: number) => v != null ? `${(v * 100).toFixed(2)}%` : "–";
const num = (v?: number, d = 2) => v != null ? v.toFixed(d) : "–";

const Metric: React.FC<{ label: string; value: string; positive?: boolean; negative?: boolean }> = ({
  label, value, positive, negative,
}) => {
  const color = positive ? "#22c55e" : negative ? "#ef4444" : "#e5e7eb";
  return (
    <div className="metric-card">
      <div className="metric-label">{label}</div>
      <div className="metric-value" style={{ color }}>{value}</div>
    </div>
  );
};

export const StatsCard: React.FC<Props> = ({ stats, title }) => (
  <div className="stats-card">
    {title && <h3 className="stats-title">{title}</h3>}
    <div className="metrics-grid">
      <Metric label="Total Return" value={pct(stats.total_return)} positive={stats.total_return > 0} negative={stats.total_return < 0} />
      <Metric label="Ann. Return"  value={pct(stats.annualised_return)} positive={stats.annualised_return > 0} negative={stats.annualised_return < 0} />
      <Metric label="Ann. Vol"     value={pct(stats.annualised_vol)} />
      <Metric label="Sharpe"       value={num(stats.sharpe)} positive={stats.sharpe > 1} negative={stats.sharpe < 0} />
      <Metric label="Sortino"      value={num(stats.sortino)} positive={stats.sortino > 1} negative={stats.sortino < 0} />
      <Metric label="Max DD"       value={pct(stats.max_drawdown)} negative />
      <Metric label="Calmar"       value={num(stats.calmar)} positive={(stats.calmar ?? 0) > 1} />
      <Metric label="Hit Rate"     value={pct(stats.hit_rate)} positive={(stats.hit_rate ?? 0) > 0.5} />
      {stats.information_ratio != null && (
        <Metric label="IR" value={num(stats.information_ratio)} positive={stats.information_ratio > 0.5} />
      )}
      {stats.alpha != null && (
        <Metric label="Alpha" value={pct(stats.alpha)} positive={stats.alpha > 0} negative={stats.alpha < 0} />
      )}
    </div>
  </div>
);

export default StatsCard;
