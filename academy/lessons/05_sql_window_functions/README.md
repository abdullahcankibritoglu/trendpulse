# Lesson 05 — SQL window functions

**Concept:** `LAG(views)` returns the previous value within a topic’s ordered time series. The first day has no prior observation, so its day-over-day change is `NULL`, not zero.

**Manual exercise:** For views `10, 14, 9`, compute changes `NULL, +4, -5`.

**Task:** Return a query that calculates `previous_day_views` and `day_over_day_change` using `LAG` partitioned by topic and ordered by date.

**Common mistakes:** Omitting `PARTITION BY`; ordering dates lexicographically in a non-ISO format; replacing the first `NULL` with zero.

**Business interpretation:** Changes show acceleration in observed attention, not its cause or commercial impact.

**Interview prompt:** When would `LEAD` be valid, and why must it be excluded from point-in-time features?

**Done when:** the SQL test returns the expected first-day NULL and second-day difference.
