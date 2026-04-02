import React, { useEffect, useState } from "react";
import { listExperiments, deleteExperiment } from "../api/client";
import { Experiment } from "../types";

interface Props {
  onSelect: (exp: Experiment) => void;
}

const pct = (v?: number) => v != null ? `${(v * 100).toFixed(1)}%` : "–";
const num = (v?: number) => v != null ? v.toFixed(2) : "–";

export const ExperimentPanel: React.FC<Props> = ({ onSelect }) => {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await listExperiments();
      setExperiments(data.experiments || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleDelete = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    await deleteExperiment(id);
    setExperiments((prev) => prev.filter((x) => x.id !== id));
  };

  if (loading) return <div className="loading">Loading experiments…</div>;

  return (
    <div className="experiment-panel">
      <div className="panel-header">
        <h3>Saved Experiments</h3>
        <button className="btn-sm" onClick={load}>Refresh</button>
      </div>
      {experiments.length === 0 ? (
        <div className="empty-state">No experiments yet – run a backtest to save one.</div>
      ) : (
        <table className="exp-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Strategy</th>
              <th>Sharpe</th>
              <th>Ann. Ret.</th>
              <th>Max DD</th>
              <th>Date</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {experiments.map((exp) => (
              <tr key={exp.id} className="exp-row" onClick={() => onSelect(exp)}>
                <td className="exp-name">{exp.name}</td>
                <td><span className="strategy-badge">{exp.strategy_type}</span></td>
                <td className="mono">{num(exp.stats?.sharpe)}</td>
                <td className={`mono ${(exp.stats?.annualised_return ?? 0) > 0 ? "pos" : "neg"}`}>
                  {pct(exp.stats?.annualised_return)}
                </td>
                <td className="mono neg">{pct(exp.stats?.max_drawdown)}</td>
                <td className="date-cell">{exp.created_at.slice(0, 10)}</td>
                <td>
                  <button className="btn-danger-sm" onClick={(e) => handleDelete(exp.id, e)}>✕</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
};

export default ExperimentPanel;
