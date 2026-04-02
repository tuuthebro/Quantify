import React from "react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { TimeSeries } from "../types";

interface Props {
  data: TimeSeries[];
  title?: string;
  color?: string;
  height?: number;
  formatY?: (v: number) => string;
}

const pct = (v: number) => `${(v * 100).toFixed(1)}%`;

export const PnLChart: React.FC<Props> = ({
  data, title = "Cumulative PnL", color = "#6366f1", height = 300, formatY = pct,
}) => {
  if (!data || data.length === 0) return <div className="empty-chart">No data</div>;
  const chartData = data.map((d) => ({ ...d, value: +d.value }));
  const minV = Math.min(...chartData.map((d) => d.value));
  return (
    <div className="chart-container">
      {title && <h3 className="chart-title">{title}</h3>}
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart data={chartData} margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
          <defs>
            <linearGradient id={`grad-${color.replace("#", "")}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={color} stopOpacity={0.3} />
              <stop offset="95%" stopColor={color} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis
            dataKey="date"
            tickFormatter={(v) => v.slice(0, 7)}
            tick={{ fill: "#9ca3af", fontSize: 11 }}
            minTickGap={60}
          />
          <YAxis
            tickFormatter={formatY}
            tick={{ fill: "#9ca3af", fontSize: 11 }}
            width={60}
          />
          <Tooltip
            contentStyle={{ background: "#1f2937", border: "1px solid #374151", borderRadius: 6 }}
            labelStyle={{ color: "#e5e7eb" }}
            formatter={(v: number) => [formatY(v), ""]}
          />
          <ReferenceLine y={minV < 1 ? 1 : 0} stroke="#6b7280" strokeDasharray="4 2" />
          <Area
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={2}
            fill={`url(#grad-${color.replace("#", "")})`}
            dot={false}
            activeDot={{ r: 4 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default PnLChart;
