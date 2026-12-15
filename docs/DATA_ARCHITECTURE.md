# Data architecture

Immutable raw evidence → Bronze validated records → Silver canonical daily parquet → Gold DuckDB analytical views → publication manifest → read-only API/frontend. Every analytical artifact carries the input SHA-256 and configuration identifier. Warehouse writes are transactional; publication uses staged files and an atomic pointer.
