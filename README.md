# TrendPulse: Wikipedia attention analysis

How does public attention change across technology, games, and films? I used two years of daily Wikipedia pageviews for 30 selected topics to explore seasonality, unusual spikes, topic comparisons, and short horizon forecasts. The notebooks show the analysis and its outputs; the small web app is a way to browse the results.

## Start with the notebooks

| Notebook | What it shows |
| --- | --- |
| [Exploratory analysis](notebooks/04_eda.ipynb) | Data checks, distributions, time series, weekday patterns, and outliers |
| [SQL analysis](notebooks/05_sql_analysis.ipynb) | DuckDB queries, window functions, coverage, ranking, and comparisons |
| [Forecasting](notebooks/06_forecasting.ipynb) | Chronological validation, baseline versus ridge, holdout errors, and intervals |
| [Statistical intelligence](notebooks/03_statistical_intelligence.ipynb) | Prior only anomaly baselines and detector behavior |
| [Timestamp correction](notebooks/02_nvidia_timestamp_corrected.ipynb) | A focused parsing issue found in the original starter notebook |

The first three notebooks contain saved results so their charts and tables can be read directly on GitHub. Run them in order after building the derived data locally.

## Data and findings

The measured results and the queries behind them are collected in [FINDINGS.md](FINDINGS.md) and [sql/analysis.sql](sql/analysis.sql).

The supplied snapshot contains **21,900 daily records**: 30 topics × 730 dates, from **2024-11-22 to 2026-11-21**. Validation found no missing topic days in this snapshot. Each observation retains its source snapshot and response hash. The underlying raw responses are preserved in `TrendPulse_history/data/raw/`.

- Attention is highly uneven. Several topics have sharp bursts, so a median and robust spread are often more useful than a plain average.
- NVIDIA reached **366,417 views on 2026-11-12** in the supplied data. That is an observed pageview spike; this dataset alone does not establish its cause.
- The corrected weekday versus weekend analysis uses 103 complete common weeks and a joint moving block bootstrap. The average log attention contrast was about **0.0119**; the primary four week block analysis gave **p≈0.013**. The small effect and selected topic catalog limit interpretation.
- Synthetic spike and sustained shift tests are reported separately. They test detector sensitivity on artificial changes, not accuracy against labeled real events.

## Forecast experiment

For each topic I compared a last value baseline, a seven day seasonal baseline, a 28 day mean, and a ridge regression model. Model choice used rolling origins in a chronological validation period. The final 20% of dates was held out from selection. Across 60 topic and horizon experiments, ridge was selected 30 times, last value 15, seasonal baseline 11, and mean 28 four times.

Average topic holdout MAE was about **1,970 views for seven day forecasts** and **2,511 views for 30 day forecasts**. Empirical interval coverage averaged **82.9%** and **72.1%**, respectively. These are descriptive averages across topics with different scales; the notebooks include per topic results. The intervals do not promise 90% coverage. See [forecast method](docs/FORECAST_METHODOLOGY.md) and [model card](docs/MODEL_CARD.md).

## SQL and code

The pipeline validates raw response structure, writes a typed daily Parquet table, and loads DuckDB. [Schema](sql/01_schema.sql), [analytical views](sql/02_analytical_views.sql), and [analysis queries](sql/analysis.sql) are readable separately. The canonical pageview view selects one completed observation per topic and day when snapshots overlap.

```text
TrendPulse_history/   original collection and immutable raw responses
notebooks/            analyses with saved tables and figures
sql/                  schema, views, and example queries
reference/trendpulse/ ingestion, validation, statistics, forecasts, API
tests/                data and methodology checks
frontend/             optional React results browser
```

## Reproduce

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/). In the repository root:

```powershell
uv sync --locked --all-groups
uv run pytest -q
uv run python -m trendpulse.pipeline --project-root .
uv run python -m trendpulse.analytics_pipeline --project-root .
```

Open `notebooks/04_eda.ipynb`, then continue through SQL and forecasting. Derived Parquet/DuckDB files are generated locally and are not committed. For the optional site, run `uv run python -m trendpulse.static_export --project-root .` and follow the [deployment guide](docs/DEPLOYMENT_GUIDE.md).

## Limits

Wikipedia pageviews are a measure of article attention, not unique people, demand, sales, or sentiment. The 30 topics were chosen deliberately and do not represent all Wikipedia. External event labels and GDELT observations were unavailable, so the analysis does not attribute spikes to news events. The latest observation is 2026-11-21; the site labels the age of this historical snapshot. Tests and publication status are recorded in [evaluation notes](EVALUATION_REPORT.md).
