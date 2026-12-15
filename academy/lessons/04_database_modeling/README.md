# Lesson 04 — Relational modelling

**Concept:** A fact table has a stable grain. For pageviews, the grain is one topic on one UTC date in one source snapshot. The compound primary key protects against accidental duplicate loads.

**Manual exercise:** Identify a key for records `(topic_id, date_utc, source_snapshot_id)`. Explain why `topic_id` alone is insufficient.

**Task:** Return the SQL that creates a minimal `fact_pageviews` table with a compound primary key and non-negative views check.

**Common mistakes:** Storing dates as unvalidated labels; using a raw response filename as the only key; allowing negative counts.

**Business interpretation:** A clear grain makes refreshes auditable and prevents duplicate data from inflating apparent attention.

**Interview prompt:** What is the difference between a logical primary key and a source-file lineage field?

**Done when:** the test confirms the required constraints are represented in the SQL.
