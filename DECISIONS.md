# Architecture decision record

## ADR-001 — Preserve raw source data in place

**Status:** accepted, 2026-11-29.

The supplied `TrendPulse_history/data/raw` files are evidence, not generated build outputs. Subsequent work reads them and creates new derivative artifacts elsewhere. This preserves source hashes and repeatability.

## ADR-002 — DuckDB is the initial analytical database

**Status:** proposed pending Gate A review, 2026-11-29.

DuckDB fits the measured local, analytical workload and can build from immutable files. Reconsider PostgreSQL only for demonstrated concurrent transactional writes or deployment requirements.

## ADR-003 — GDELT is unavailable until independently ingested

**Status:** accepted, 2026-11-29.

The starter includes feasibility code but no GDELT raw responses. All GDELT-derived features, event explanations, and evaluations remain unavailable. Future ingestion must record rate-limit outcomes and checkpoints.

## ADR-004 — Timestamp parsing must be explicit

**Status:** accepted, 2026-11-29.

Wikimedia timestamps use `YYYYMMDD00`; generic pandas parsing fails in the supplied notebook. Future parsing uses the documented explicit format and UTC semantics.

## ADR-005 — Bronze, Silver, Gold with Parquet and DuckDB

**Status:** accepted, 2026-11-29.

Bronze stores immutable source JSON plus response metadata. Silver produces typed validated Parquet without imputation. Gold materializes a local DuckDB dimensional model. This makes source evidence, reproducible transformations, and analytical SQL separate concerns.

## ADR-006 — Point-in-time source discipline

**Status:** accepted, 2026-11-29.

Every pageview fact retains its source snapshot and raw response hash. Future feature/model work must select information available at or before its prediction timestamp; `LEAD` is allowed only in descriptive views, never as a training feature.

## ADR-007 — GDELT remains optional

**Status:** accepted, 2026-11-29.

The provider persists retry/circuit-breaker state and reports unavailable/rate-limited status. The Wikimedia pipeline, Parquet output, and Gold warehouse must still complete with zero media rows.

## ADR-008 — Gate C operational statistics are prior-only

**Status:** accepted, 2026-11-29.

Rolling operational baselines use `shift(1)` before every window. Descriptive full-history summaries are retained but never reused as operational anomaly features.
