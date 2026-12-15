# Metric definitions

All windows are calendar-day windows and exclude future data. Growth compares non-overlapping windows. Baselines use only observations strictly before the target day. Anomaly flags are nullable when history is missing, in warmup, or mathematically undefined. Momentum combines log growth over 7/30 days and prior volatility, bounded with `tanh`.
