export interface TimeSeries {
  date: string;
  value: number;
}

export interface SignalScore {
  ticker: string;
  score: number;
}

export interface BacktestStats {
  total_return: number;
  annualised_return: number;
  annualised_vol: number;
  sharpe: number;
  sortino: number;
  max_drawdown: number;
  calmar: number;
  hit_rate: number;
  n_days: number;
  information_ratio?: number;
  alpha?: number;
}

export interface BacktestResult {
  name: string;
  stats: BacktestStats;
  metadata: Record<string, unknown>;
  returns: TimeSeries[];
  cumulative: TimeSeries[];
  drawdown: TimeSeries[];
  turnover: TimeSeries[];
}

export interface Experiment {
  id: number;
  name: string;
  description?: string;
  strategy_type: string;
  created_at: string;
  stats?: BacktestStats;
}

export interface ICRanking {
  signal: string;
  mean_ic: number;
  ic_std: number;
  ir: number;
  pct_positive: number;
}

export interface RegimeSummary {
  current: string;
  bull_pct: number;
  bear_pct: number;
  high_vol_pct: number;
}
