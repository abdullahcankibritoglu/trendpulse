# Data dictionary — Gate A baseline

## Observed raw source: Wikimedia pageviews

| Field | Type | Meaning | Rule |
|---|---|---|---|
| topic_id | string | Catalog identifier supplied by the project | Keep alongside every derived row. |
| timestamp | string | UTC daily timestamp (`YYYYMMDD00`) | Parse explicitly with `%Y%m%d%H`; do not infer. |
| date_utc | date | Derived UTC calendar day | Must be within the selected batch range. |
| views | integer | Daily page views from Wikimedia | Non-negative; represents requests, not people. |
| article | string | Exact English Wikipedia article title returned | Do not silently combine redirects or title changes. |
| project | string | Wikimedia project | Expected `en.wikipedia`. |
| access | string | Access dimension | Expected `all-access`. |
| agent | string | Agent dimension | Expected `user`. |
| granularity | string | Aggregation interval | Expected `daily`. |

The audited snapshot is `2024-11-22` through `2026-11-21`, 30 topics, and 21,900 observations. Its published request metadata and SHA-256 hashes remain the provenance record.

## Planned, not-yet-available data

| Relation/field | Intended meaning | Gate A status |
|---|---|---|
| fact_news_coverage.coverage_pct | GDELT timeline coverage percentage, not article count | No historical GDELT files supplied. |
| dim_topic | Topic label, category, exact source identities | To be built from catalog. |
| feature_* | Training-window-derived statistics and lags | Not implemented. |
| event_* | Detector outputs and method parameters | Not implemented. |
| forecast_* | Predictions, baselines, folds, and metrics | Not implemented. |

## Gate B Gold relations

| Relation | Grain/key | Lineage and meaning |
|---|---|---|
| ingestion_runs | `ingestion_run_id` | Derived pipeline run, source snapshot, manifest path and status. |
| dim_topic | `topic_id` | Source catalog label, category and exact Wikimedia article. |
| dim_date | `date_utc` | UTC calendar attributes. |
| fact_pageviews | `(topic_id, date_utc, source_snapshot_id)` | Validated Wikimedia view count and raw response SHA-256. |
| fact_media_coverage | `(topic_id, date_utc, source_name)` | Optional observed coverage percentage only; absent row means unavailable. |
| data_quality_results | `(ingestion_run_id, rule_name)` | Metric and status recorded by the reproducible Silver validation. |

## Gate C analytical relations

`statistical_intelligence` is one topic/UTC-date row containing observed views, prior-only rolling baselines, interest ratio, seasonality fields, detector scores/flags, warm-up status, and method configuration encoded by field names. `topic_descriptives`, `category_descriptives`, `spearman_correlations`, `seasonality_autocorrelation`, `hypothesis_tests`, and `synthetic_benchmark` are derived analytical evidence; the last is explicitly synthetic.
