# TrendPulse

TrendPulse turns a fixed catalog of Wikipedia pageviews into evidence-linked public-attention research. The supplied snapshot contains 30 topics, 730 daily observations per topic, and 21,900 validated rows spanning 2024-11-22 through 2026-11-21. It measures attention; it does not infer purchases, sentiment, unique visitors, or causes.

## Run locally

Requires Python 3.12, `uv`, Node 22, and pnpm 10. From the repository root:

```powershell
uv sync --locked --all-groups
uv run pytest -q
uv run python -m trendpulse.pipeline --project-root .
uv run python -m trendpulse.analytics_pipeline --project-root .
uv run python -m trendpulse.static_export --project-root .
uv run uvicorn trendpulse.api:app --host 127.0.0.1 --port 8000
```

In another terminal, run `pnpm install --frozen-lockfile` and `pnpm run dev` from `frontend/`. The frontend reads the local API and can fall back to the generated static snapshot.

## Publish today

The [Pages workflow](.github/workflows/pages.yml) rebuilds data and the frontend, then publishes a static site. Create a public GitHub repository, push the `portfolio-completion` branch, set Settings → Pages → Build and deployment → GitHub Actions, and run **Publish TrendPulse**. Confirm the workflow's deployment URL and test it on desktop and phone. A public URL is not yet verified.

The public Pages site contains only exported analytical JSON; the local FastAPI service is available for development. The repository includes the original Wikimedia response evidence. Review its size and public visibility before pushing. No secrets belong in Git.

## What the numbers mean

Seven and thirty day growth compare adjacent, nonoverlapping windows. Momentum is a bounded descriptive index, not a probability. Forecasts are selected by chronological validation among simple baselines and ridge, then measured on a separate temporal holdout. Prediction bands come from validation residuals and carry no guaranteed coverage. Missing media enrichment is displayed as unavailable.

Methodology: [metrics](docs/METRIC_DEFINITIONS.md), [trends](docs/TREND_METHODOLOGY.md), [forecasts](docs/FORECAST_METHODOLOGY.md), [model card](docs/MODEL_CARD.md). Data and operations: [architecture](docs/DATA_ARCHITECTURE.md), [deployment](docs/DEPLOYMENT_GUIDE.md), [runbook](docs/OPERATIONS_RUNBOOK.md).

`TrendPulse_history/data/raw/**` is immutable evidence. Never overwrite it during refresh. The educational `academy/` is separate from the production `reference/` code.
