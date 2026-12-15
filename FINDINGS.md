# Findings from the supplied Wikipedia snapshot

These results come from `sql/analysis.sql` against the local DuckDB warehouse and the saved forecast evaluation. They are a dated analysis of 30 deliberately selected article pages, not a survey of the whole web. Last observation: **2026-11-21**.

## Data coverage

The canonical panel has **21,900 observations**: 30 topics × 730 calendar days, 2024-11-22 to 2026-11-21. The SQL quality query found zero null view counts. This confirms panel completeness for this particular snapshot, not that every Wikimedia request or article identity is equally reliable.

## Recent comparable attention

At the final date, Grand Theft Auto V had **430,706 views over seven days**, versus **116,026 in the preceding seven days** (+271.2%). Minecraft rose 35.7%, Dune (2021) 35.3%, and Elden Ring 21.1% on the same non-overlapping comparison. These are attention movements; no external event has been verified as their cause.

## Departures and category differences

The largest robust anomaly score was Roblox on 2026-08-10: **1,901,723 views**, robust z ≈ **5,369**. Scores can become extremely large when the prior median absolute deviation is small, so this number is a ranking signal rather than an interpretable probability. Google and NVIDIA also had pronounced single-day departures. The final-day rule-based states were 11 Stable, 9 Rising, 5 Cooling, 3 Declining, and 2 Emerging.

Using one median per topic, the median topic daily views were **5,781** for technology, **4,996** for films, and **2,154** for games (10 topics in each category). Category labels were hand selected, and page popularity is not commercial demand.

## Forecast evaluation

The saved evaluation contains **60 topic/horizon combinations** (30 topics × 7 and 30 days). Models were selected on a chronological validation window; the final 20% was held out. On the holdout, median topic WAPE was **16.7% for 7 days** and **21.2% for 30 days**. Median empirical interval coverage was **83.6%** and **73.3%**, respectively, below the 90% residual quantile used to construct the intervals. These intervals have no calibrated 90% coverage claim. Seven-day selection chose ridge for 20 topics, naive for 7, seasonal naive for 2, and mean-28 for 1. Thirty-day selection chose ridge for 10, seasonal naive for 9, naive for 8, and mean-28 for 3.

## Reproduce

Run `uv run python -m trendpulse.pipeline --project-root .`, then `uv run python -m trendpulse.analytics_pipeline --project-root .`. Open `data/warehouse/trendpulse.duckdb` with DuckDB and execute each query in [`sql/analysis.sql`](sql/analysis.sql). The forecast summary comes from `data/analytical/20241122_20261121_b2dbd7c55c69/forecasts/forecast_evaluation.json`.
