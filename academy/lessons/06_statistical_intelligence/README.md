# Lesson 06 — Statistical intelligence lab

This independent lab covers EDA/descriptive distributions, hypothesis testing, effect size/CI interpretation, rolling statistics, seasonality/autocorrelation, interest ratios, classical and robust Z, percentiles, temporal leakage, and synthetic anomaly evaluation.

**Mathematics:** for target `t`, a prior-only mean is `mean(x[t-w:t-1])`; interest is `x_t / median(x[t-28:t-1])`; robust Z is `(x_t-median)/(1.4826×MAD)`. The target must never appear in its own baseline.

**Manual exercise:** For history `[10, 12, 11, 13]` and target `26`, calculate the 4-day mean, median, interest ratio, and explain why adding 26 to the baseline leaks information. A spike injection is an artificial label, not an observed event.

**Task:** Implement the prior-only rolling mean and a safe interest ratio. Then explain how you would use block permutation rather than independent daily tests for weekday/weekend data.

**Common mistakes:** fitting on future days; treating zero MAD as score zero; treating synthetic detection rate as real accuracy; interpreting a small significant effect as commercially important.

**Business interpretation:** pageview departures are attention signals, not sales or causal proof.

**Interview prompt:** How would you test weekday effects while preserving time dependence, and why must detector thresholds be frozen before evaluation?

**Done when:** the tests pass, undefined zero denominators are preserved as `None`, and your written answer addresses leakage.
