import React from "react";
import { SignalScore } from "../types";

interface Props {
  longs: SignalScore[];
  shorts: SignalScore[];
  signalType: string;
  date?: string;
  loading?: boolean;
}

const ScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  const abs = Math.abs(score);
  const color = score > 0 ? "#22c55e" : "#ef4444";
  const bg = score > 0 ? "#14532d22" : "#7f1d1d22";
  return (
    <span style={{
      color, background: bg,
      padding: "2px 8px", borderRadius: 4,
      fontSize: 12, fontWeight: 600, fontFamily: "monospace",
    }}>
      {score > 0 ? "+" : ""}{score.toFixed(3)}
    </span>
  );
};

export const SignalTable: React.FC<Props> = ({ longs, shorts, signalType, date, loading }) => {
  if (loading) return <div className="loading">Computing signals…</div>;

  return (
    <div className="signal-table-container">
      <div className="signal-meta">
        <span className="signal-type-badge">{signalType}</span>
        {date && <span className="signal-date">{date}</span>}
      </div>
      <div className="signal-columns">
        <div className="signal-col">
          <h4 className="col-header long-header">Long</h4>
          <table className="signal-tbl">
            <thead>
              <tr><th>Ticker</th><th>Score</th></tr>
            </thead>
            <tbody>
              {longs.map((s) => (
                <tr key={s.ticker}>
                  <td className="ticker-cell">{s.ticker}</td>
                  <td><ScoreBadge score={s.score} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="signal-col">
          <h4 className="col-header short-header">Short</h4>
          <table className="signal-tbl">
            <thead>
              <tr><th>Ticker</th><th>Score</th></tr>
            </thead>
            <tbody>
              {shorts.map((s) => (
                <tr key={s.ticker}>
                  <td className="ticker-cell">{s.ticker}</td>
                  <td><ScoreBadge score={s.score} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default SignalTable;
