import React from "react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { TimeSeries } from "../types";

interface Props {
  data: TimeSeries[];
  height?: number;
}

export const DrawdownChart: React.FC<Props> = ({ data, height = 180 }) => {
  if (!data || data.length === 0) return null;
  const chartData = data.map((d) => ({ date: d.date, value: +d.value * 100 }));
  return (
    <div className="chart-container">
      <h3 className="chart-title">Drawdown</h3>
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart data={chartData} margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
          <defs>
            <linearGradient id="dd-grad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis dataKey="date" tickFormatter={(v) => v.slice(0, 7)} tick={{ fill: "#9ca3af", fontSize: 11 }} minTickGap={60} />
          <YAxis tickFormatter={(v) => `${v.toFixed(0)}%`} tick={{ fill: "#9ca3af", fontSize: 11 }} width={50} />
          <Tooltip
            contentStyle={{ background: "#1f2937", border: "1px solid #374151", borderRadius: 6 }}
            formatter={(v: number) => [`${v.toFixed(2)}%`, "Drawdown"]}
          />
          <ReferenceLine y={0} stroke="#6b7280" />
          <Area type="monotone" dataKey="value" stroke="#ef4444" strokeWidth={1.5} fill="url(#dd-grad)" dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default DrawdownChart;
