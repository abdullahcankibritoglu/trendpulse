# Deployment guide

## Free public site

GitHub Pages can publish the generated static React application from a public repository on GitHub Free. The workflow in `.github/workflows/pages.yml` validates the source, rebuilds analytics from immutable evidence, exports 122 API-compatible JSON files, builds the frontend, and deploys `frontend/dist`. It uses no paid hosting tier. GitHub account limits and terms still apply.

1. Create a public GitHub repository and push the `portfolio-completion` branch. There is no remote configured in this local clone.
2. In repository Settings → Pages, select **GitHub Actions** as build and deployment source.
3. Open Actions → **Publish TrendPulse** → Run workflow on `portfolio-completion`.
4. Open the resulting deployment URL. Check Discover, topic chart, compare, forecast, watchlist persistence, report download, and mobile navigation. Only call the site live once the URL returns the expected data.

The static site uses generated JSON and needs no running backend. It reflects the last included 2026-11-21 observation, not live daily Wikimedia data. A future refresh must ingest a new immutable snapshot, validate it, then republish. The workflow currently rebuilds the supplied snapshot; it does not perform autonomous daily collection.

## Local API

Run the data and analytics pipelines from `README.md`, then `uv run uvicorn trendpulse.api:app --host 127.0.0.1 --port 8000`. The API reads DuckDB and Parquet locally. Do not expose the development server on the internet without a managed production process, rate limiting, and access controls where needed.

No public URL was deployed or verified in this workspace. Figma V2 edits are separately blocked by the connected account's Starter plan call limit.
