# Lesson 03 — Quality validation

**Concept:** Expected coverage is one unique topic-date key per calendar day. Missingness and duplicates are different defects: `missing = expected_dates − observed_dates`; duplicates violate uniqueness even if row count looks correct.

**Manual exercise:** Expected dates are `{1,2,3}`, observed dates `{1,1,3}`. Report one duplicate and one missing date.

**Task:** Return quality metrics from the supplied list of ISO dates.

**Common mistakes:** Imputing missing observations with zero; only comparing counts; discarding duplicate evidence.

**Business interpretation:** Quality gates keep a source outage from becoming a supposed attention drop.

**Interview prompt:** When should invalid records be quarantined rather than repaired?

**Done when:** the lesson tests pass without imputing data.
