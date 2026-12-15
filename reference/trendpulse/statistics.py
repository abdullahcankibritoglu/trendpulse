"""Gate C descriptive and point-in-time statistical intelligence engine."""
from __future__ import annotations

from pathlib import Path
import json
import hashlib
import duckdb
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import IsolationForest
from statsmodels.tsa.stattools import acf, pacf

MAD_SCALE = 1.4826
WINDOWS = (7, 14, 28, 56)


def load_pageviews(parquet: Path) -> pd.DataFrame:
    db = duckdb.connect(":memory:")
    frame = db.execute("SELECT * FROM read_parquet(?) ORDER BY topic_id, date_utc", [str(parquet)]).df()
    db.close()
    frame["input_parquet_sha256"] = hashlib.sha256(parquet.read_bytes()).hexdigest()
    # DuckDB Date values are calendar days. Keep them as UTC-naive midnights in
    # pandas so derived Parquet retains a DATE-compatible canonical grain.
    frame["date_utc"] = pd.to_datetime(frame["date_utc"], utc=True).dt.tz_localize(None)
    return frame


def _mad(values: np.ndarray) -> float:
    median = np.median(values)
    return float(np.median(np.abs(values - median)))


def _features(topic: pd.DataFrame, iforest_calibration_days: int = 365) -> pd.DataFrame:
    g = topic.copy().sort_values("date_utc").reset_index(drop=True)
    g["date_utc"] = pd.to_datetime(g.date_utc, utc=True).dt.tz_localize(None)
    if g.empty or g.topic_id.nunique() != 1 or g.date_utc.duplicated().any():
        raise ValueError("Expected one nonempty topic with unique dates")
    if not g.date_utc.eq(g.date_utc.dt.normalize()).all():
        raise ValueError("Dates must be UTC midnight")
    if (g.views.dropna() < 0).any() or not np.isfinite(g.views.dropna()).all():
        raise ValueError("Views must be finite and nonnegative")
    topic_id = g.topic_id.iloc[0]
    g = g.set_index("date_utc").reindex(pd.date_range(g.date_utc.min(), g.date_utc.max(), freq="D")).rename_axis("date_utc").reset_index()
    g["topic_id"] = topic_id
    x = g["views"].astype(float)
    history = x.shift(1)  # Every operational baseline excludes the target observation.
    for window in WINDOWS:
        rolling = history.rolling(window, min_periods=window)
        mean, median = rolling.mean(), rolling.median()
        std, mad = rolling.std(ddof=1), rolling.apply(_mad, raw=True)
        g[f"rolling_mean_{window}"] = mean
        g[f"rolling_median_{window}"] = median
        g[f"rolling_std_{window}"] = std
        g[f"rolling_mad_{window}"] = mad
    g["ewm_mean_28"] = history.ewm(span=28, min_periods=28, adjust=False).mean()
    base = g["rolling_median_28"]
    g["interest_ratio_28"] = np.where(base > 0, x / base, np.nan)
    g["interest_ratio_status"] = np.where(base.isna(), "warmup", np.where(base <= 0, "undefined_zero_baseline", "available"))
    std = g["rolling_std_28"]
    g["zscore_28"] = np.where(std > 0, (x - g["rolling_mean_28"]) / std, np.nan)
    g["zscore_flag_28"] = g["zscore_28"] >= 3.0
    mad = g["rolling_mad_28"]
    g["robust_zscore_28"] = np.where(mad > 0, (x - base) / (MAD_SCALE * mad), np.nan)
    g["robust_zscore_flag_28"] = g["robust_zscore_28"] >= 3.5
    threshold = history.rolling(56, min_periods=56).quantile(0.95)
    g["percentile_95_56"] = threshold
    g["percentile_excess_56"] = x - threshold
    g["percentile_flag_56"] = x > threshold
    dow = g["date_utc"].dt.dayofweek
    g["day_of_week"] = dow
    g["seasonal_mean_8"] = g.groupby(dow, group_keys=False)["views"].transform(lambda s: s.shift(1).rolling(8, min_periods=8).mean())
    g["seasonal_std_8"] = g.groupby(dow, group_keys=False)["views"].transform(lambda s: s.shift(1).rolling(8, min_periods=8).std(ddof=1))
    g["seasonal_zscore_8"] = np.where(g["seasonal_std_8"] > 0, (x - g["seasonal_mean_8"]) / g["seasonal_std_8"], np.nan)
    g["seasonal_flag_8"] = g["seasonal_zscore_8"] >= 3.0
    g["iforest_score"] = np.nan
    g["iforest_flag"] = False
    g["iforest_fit_cutoff"] = pd.NaT
    if len(g) > iforest_calibration_days and x.iloc[:iforest_calibration_days].notna().all() and x.iloc[:iforest_calibration_days].nunique() > 1:
        raw = np.c_[np.log1p(x.to_numpy()), np.sin(2 * np.pi * dow / 7), np.cos(2 * np.pi * dow / 7)]
        model = IsolationForest(n_estimators=200, contamination=0.05, random_state=20261129)
        model.fit(raw[:iforest_calibration_days])
        scores = np.full(len(g), np.nan)
        valid = np.isfinite(raw).all(axis=1)
        scores[valid] = model.score_samples(raw[valid])
        cutoff = np.quantile(scores[:iforest_calibration_days], 0.05)
        g.loc[iforest_calibration_days:, "iforest_score"] = scores[iforest_calibration_days:]
        g.loc[iforest_calibration_days:, "iforest_flag"] = scores[iforest_calibration_days:] < cutoff
        g.loc[iforest_calibration_days:, "iforest_fit_cutoff"] = g.date_utc.iloc[iforest_calibration_days-1]
    for flag, score, warmup in [("zscore_flag_28", "zscore_28", 28), ("robust_zscore_flag_28", "robust_zscore_28", 28), ("percentile_flag_56", "percentile_excess_56", 56), ("seasonal_flag_8", "seasonal_zscore_8", 56), ("iforest_flag", "iforest_score", iforest_calibration_days)]:
        available = g[score].notna() & x.notna()
        g[flag] = g[flag].astype("boolean").where(available, pd.NA)
        g[flag + "_status"] = np.where(x.isna(), "missing_observation", np.where(np.arange(len(g)) < warmup, "warmup", np.where(available, "available", "undefined_or_incomplete_history")))
    g["historical_sample_count_28"] = history.rolling(28, min_periods=1).count()
    g["method_config_id"] = "historical-statistics-v2"
    g["baseline_cutoff"] = g.date_utc - pd.Timedelta(days=1)
    g["calculation_status"] = np.where(g["rolling_median_28"].isna(), "warmup", "available")
    return g


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([_features(group) for _, group in frame.groupby("topic_id", sort=True)], ignore_index=True)


def eda_tables(frame: pd.DataFrame, catalog: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    meta = pd.DataFrame(json.loads(catalog.read_text(encoding="utf-8"))).rename(columns={"id": "topic_id"})
    df = frame.merge(meta[["topic_id", "label", "category"]], on="topic_id", validate="many_to_one")
    rows = []
    autocorr = []
    for topic, g in df.groupby("topic_id"):
        v = g.views.astype(float)
        rows.append({"topic_id": topic, "count": len(g), "mean": v.mean(), "median": v.median(), "variance": v.var(ddof=1), "std": v.std(ddof=1), "q05": v.quantile(.05), "q25": v.quantile(.25), "q75": v.quantile(.75), "q95": v.quantile(.95), "iqr": v.quantile(.75)-v.quantile(.25), "skewness": v.skew(), "kurtosis_excess": v.kurt(), "log_skewness": np.log1p(v).skew(), "start_views": v.iloc[0], "end_views": v.iloc[-1], "pct_change_start_end": (v.iloc[-1]/v.iloc[0]-1) if v.iloc[0] else np.nan})
        values = np.log1p(v).to_numpy()
        autocorr.append({"topic_id": topic, "acf_1": acf(values, nlags=7, fft=True)[1], "acf_7": acf(values, nlags=7, fft=True)[7], "pacf_1": pacf(values, nlags=7, method="ywm")[1], "pacf_7": pacf(values, nlags=7, method="ywm")[7]})
    topic_stats = pd.DataFrame(rows).merge(meta[["topic_id", "label", "category"]], on="topic_id")
    category = topic_stats.groupby("category", as_index=False).agg(topics=("topic_id", "count"), median_topic_views=("median", "median"), median_topic_iqr=("iqr", "median"), median_log_skew=("log_skewness", "median"))
    pivot = df.pivot(index="date_utc", columns="topic_id", values="views")
    correlation_matrix = pivot.corr(method="spearman")
    correlation_matrix.index.name, correlation_matrix.columns.name = "topic_a", "topic_b"
    corr = correlation_matrix.stack().rename("spearman_rho").reset_index()
    season = df.assign(day_of_week=df.date_utc.dt.dayofweek).groupby(["topic_id", "day_of_week"], as_index=False).agg(mean_views=("views", "mean"), median_views=("views", "median"), observations=("views", "count"))
    return topic_stats, category, corr, pd.DataFrame(autocorr).merge(meta[["topic_id", "category"]], on="topic_id").merge(season, on="topic_id")


def weekday_weekend_test(frame: pd.DataFrame, seed: int = 20261129, iterations: int = 2000) -> pd.DataFrame:
    """Joint circular moving-block bootstrap of complete calendar-week contrasts.

    Topics are fixed and resampled together; blocks retain local serial dependence.
    Approximate centered-bootstrap null assumes weakly stationary weekly contrasts.
    Block lengths are predeclared sensitivity analyses, not separate discoveries.
    """
    df = frame.copy()
    df["date_utc"] = pd.to_datetime(df.date_utc, utc=True).dt.tz_localize(None)
    if df.duplicated(["topic_id", "date_utc"]).any():
        raise ValueError("Duplicate topic/date")
    df["weekday"] = df.date_utc.dt.dayofweek
    df["week"] = df.date_utc - pd.to_timedelta(df.weekday, unit="D")
    complete = df.groupby(["topic_id", "week"]).filter(lambda g: len(g) == 7 and g.weekday.nunique() == 7 and g.views.notna().all())
    contrasts = complete.groupby(["topic_id", "week"]).apply(lambda g: np.log1p(g.loc[g.weekday < 5, "views"].mean()) - np.log1p(g.loc[g.weekday >= 5, "views"].mean()), include_groups=False)
    if contrasts.empty:
        raise ValueError("No complete calendar weeks")
    panel = contrasts.unstack("topic_id").reindex(columns=sorted(df.topic_id.unique())).sort_index()
    # Avoid joining observations across missing weeks: require a complete common calendar.
    panel = panel.reindex(pd.date_range(panel.index.min(), panel.index.max(), freq="7D"))
    if panel.isna().any().any():
        raise ValueError("Joint inference requires complete common weeks across topics")
    values = panel.to_numpy(); n = len(values)
    if n < 16 or iterations < 100:
        raise ValueError("Need at least 16 common weeks and 100 resamples")
    observed = float(values.mean()); records = []
    for block in (2, 4, 8):
        rng = np.random.default_rng(seed + block)
        estimates = []
        for _ in range(iterations):
            starts = rng.integers(0, n, size=int(np.ceil(n / block)))
            indices = ((starts[:, None] + np.arange(block)) % n).ravel()[:n]
            estimates.append(values[indices, :].mean())
        estimates = np.asarray(estimates)
        null = estimates - observed
        records.append({"question": "weekday_vs_weekend_log_attention", "method": "joint_circular_moving_block_bootstrap", "block_weeks": block, "primary_analysis": block == 4, "effect_log_ratio": observed, "ci_low": float(np.quantile(estimates, .025)), "ci_high": float(np.quantile(estimates, .975)), "p_value": float((1 + np.sum(np.abs(null) >= abs(observed))) / (iterations + 1)), "n_weekly_pairs": values.size, "n_common_weeks": n, "seed": seed + block, "limitation": "Approximate inference assumes weakly stationary weekly contrasts; circular boundaries and block choice matter. Fixed purposive topics, no population inference."})
    return pd.DataFrame(records)


def inject_and_benchmark(frame: pd.DataFrame, seed: int = 20261129) -> pd.DataFrame:
    rng = np.random.default_rng(seed); records=[]
    for topic, g in frame.groupby("topic_id", sort=True):
        g = g.sort_values("date_utc").reset_index(drop=True)
        values=g.views.to_numpy(dtype=float).copy(); n=len(values); start=365
        if n < 579:
            raise ValueError("Synthetic evaluation needs at least 579 daily observations")
        spike=start+int(rng.integers(30,90)); shift=start+int(rng.integers(140,200)); labels=np.zeros(n,dtype=bool)
        values[spike] *= 4; labels[spike]=True; values[shift:shift+14] *= 2; labels[shift:shift+14]=True
        altered=g.copy(); altered["views"]=np.rint(values).astype(int); out=_features(altered)
        original = _features(g)
        for method, column in [("zscore","zscore_flag_28"),("robust_zscore","robust_zscore_flag_28"),("percentile","percentile_flag_56"),("seasonal_zscore","seasonal_flag_8"),("isolation_forest","iforest_flag")]:
            flags=out[column].fillna(False).to_numpy(dtype=bool)
            baseline_flags = original[column].fillna(False).to_numpy(dtype=bool)
            outside = ~labels & (np.arange(n) >= start)
            for event_type, begin, end in [("spike", spike, spike+1), ("sustained_shift", shift, shift+14)]:
                eligible = out[column].iloc[begin:end].notna().any()
                first = np.flatnonzero(flags[begin:end])
                records.append({"topic_id":topic,"method":method,"event_type":event_type,"eligible":int(eligible),"injected_points":end-begin,"detected_in_injected_interval":float(bool(first.size)) if eligible else np.nan,"first_detection_delay_days":int(first[0]) if first.size else np.nan,"alerts_outside_injected_evaluation":int((flags & outside).sum()),"original_alerts_outside_injected_evaluation":int((baseline_flags & outside).sum()),"seed":seed})
    result=pd.DataFrame(records)
    return result.groupby(["method", "event_type"],as_index=False).agg(topics=("topic_id","count"), eligible_events=("eligible","sum"), detection_rate=("detected_in_injected_interval","mean"), median_delay_days=("first_detection_delay_days","median"), alerts_outside_injected_evaluation=("alerts_outside_injected_evaluation","sum"), original_alerts_outside_injected_evaluation=("original_alerts_outside_injected_evaluation","sum"), seed=("seed","first"))


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); db=duckdb.connect(":memory:"); db.register("frame",frame); db.execute("COPY frame TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",[str(path)])
