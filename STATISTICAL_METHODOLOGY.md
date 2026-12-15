# Statistical methodology — Gate C

All operational values are calculated per topic/day from data strictly before the target day. For a window of size `w`, baseline inputs are `x[t-w:t-1]`; warm-up rows are explicitly unavailable.

- Interest ratio: `x_t / median(x[t-28:t-1])`; zero/nonpositive baseline produces no ratio.
- Classical Z: `(x_t - mean(history)) / sd(history)` with 28 prior days; zero SD is undefined.
- Robust Z: `(x_t - median(history)) / (1.4826 × MAD(history))`; 1.4826 makes MAD consistent with normal-distribution SD, an assumption not imposed on the data. Zero MAD is undefined.
- Percentile: `x_t > q95(x[t-56:t-1])`.
- Seasonal Z: compare only with the prior eight observations sharing the same weekday.
- Isolation Forest: per-topic log-view/day-of-week model fit only on days 1–365; the 5th percentile calibration score is frozen and used only after day 365.

The engine produces 7/14/28/56 prior-only rolling mean, median, SD and MAD, plus 28-day EWM. ACF/PACF are retrospective descriptive summaries, not predictive features. Raw/log distribution summaries and Spearman correlations are descriptive; the purposive catalog is not a random population sample.

Weekday/weekend inference uses within-week label-swapping permutation (2,000 seeded draws) and bootstrap confidence intervals rather than independent daily t-tests. It preserves weekly blocks but does not make the topic catalog representative. Benjamini-Hochberg correction is reserved for future families of multiple topic-level hypotheses; Gate C reports one confirmatory contrast.
