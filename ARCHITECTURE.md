# Target architecture

## Decision

Use **DuckDB** as the analytical store for the reference implementation. The known workload is a single-machine, append-oriented analytical pipeline with 21,900 initial observations; PostgreSQL would add operational complexity without a demonstrated multi-user write requirement. The database must be reproducible from raw files.

## Implemented Gate B layers

- **Bronze:** immutable Wikimedia JSON remains in `TrendPulse_history/data/raw/`; discovery verifies every final response against its metadata SHA-256 and produces a separate source manifest. The incremental collector writes only into a new snapshot directory, records attempts/checkpoints, uses `Retry-After` plus exponential backoff, and skips verified prior responses.
- **Silver:** explicit UTC parsing, dimensional/schema checks, duplicate/missing checks, quarantine records, a data-quality report, and a typed ZSTD Parquet export.
- **Gold:** DuckDB holds `dim_topic`, `dim_date`, `fact_pageviews`, optional `fact_media_coverage`, `ingestion_runs`, and `data_quality_results`. The fact grain is one `(topic_id, date_utc, source_snapshot_id)`. Its topic/date indexes support the documented coverage and day-range queries.

GDELT is an optional provider. No `fact_media_coverage` row means unavailable coverage, never zero coverage.

## Gate C analytical layer

`data/analytical/<snapshot>/` contains derived EDA, statistical-intelligence, hypothesis, and synthetic-benchmark Parquet tables. The same relations are loaded into DuckDB. Operational features are calculated from shifted historical windows; retrospective descriptive relations are labelled separately.

## Proposed flow

```text
immutable source snapshots
  Wikimedia JSON        GDELT JSON / failure manifests
          \                 /
           validation + source lineage
                    |
        staged, typed Parquet relations
                    |
      DuckDB dimensions, facts, and features
                    |
  analysis / events / forecasts / evaluation artifacts
                    |
          FastAPI read API
                    |
          React + TypeScript UI
```

## Boundaries

- **Raw:** original response bytes and request/response metadata only; write-once paths keyed by source and batch.
- **Staging:** typed daily observations and source-quality outcomes; no imputation.
- **Warehouse:** `dim_topic`, `dim_date`, `fact_attention_daily`, `fact_news_coverage`, lineage tables, and materialized feature/event/forecast outputs.
- **Analytics:** parameterized, versioned runs. Event explanations may only join documented source records and must state uncertainty.
- **Serving:** FastAPI returns only persisted pipeline outputs and explicit availability fields. React never calculates or invents analytical values.
- **Academy:** separate fixtures, incomplete tasks, tests, and reference solutions; it must not import reference implementation solutions as exercise code.

## Initial implementation layout (post approval)

```text
reference/{ingestion,validation,warehouse,analytics,api,tests}
frontend/
academy/{lessons,fixtures,solutions,tests,tools}
docs/
```
