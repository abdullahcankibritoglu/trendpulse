# Forecast methodology

Forecasts are optional, CPU-only, and evaluated chronologically: 60% training, 20% model selection, and an untouched 20% holdout. Candidates are naive, seasonal-naive, mean-28, and bounded ridge on log-transformed lag features. Intervals are empirical validation residual quantiles by lead; they have no nominal coverage guarantee.
