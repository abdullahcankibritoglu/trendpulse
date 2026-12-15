"""Gate C descriptive and point-in-time statistical intelligence engine."""
from __future__ import annotations

from pathlib import Path
import json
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
    frame = db.execute("SELECT topic_id, date_utc, views FROM read_parquet(?) ORDER BY topic_id, date_utc", [str(parquet)]).df()
    # DuckDB Date values are calendar days. Keep them as UTC-naive midnights in
    # pandas so derived Parquet retains a DATE-compatible canonical grain.
    frame["date_utc"] = pd.to_datetime(frame["date_utc"], utc=True).dt.tz_localize(None)
    return frame


def _mad(values: np.ndarray) -> float:
    median = np.median(values)
    return float(np.median(np.abs(values - median)))


def _features(topic: pd.DataFrame, iforest_calibration_days: int = 365) -> pd.DataFrame:
    g = topic.copy().sort_values("date_utc").reset_index(drop=True)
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
    if len(g) > iforest_calibration_days:
        raw = np.c_[np.log1p(x.to_numpy()), np.sin(2 * np.pi * dow / 7), np.cos(2 * np.pi * dow / 7)]
        model = IsolationForest(n_estimators=200, contamination=0.05, random_state=20261129)
        model.fit(raw[:iforest_calibration_days])
        scores = model.score_samples(raw)
        cutoff = np.quantile(scores[:iforest_calibration_days], 0.05)
        g.loc[iforest_calibration_days:, "iforest_score"] = scores[iforest_calibration_days:]
        g.loc[iforest_calibration_days:, "iforest_flag"] = scores[iforest_calibration_days:] < cutoff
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
    df = frame.copy(); df["week"] = df.date_utc.dt.isocalendar().year.astype(str) + "-" + df.date_utc.dt.isocalendar().week.astype(str)
    df["weekday"] = df.date_utc.dt.dayofweek < 5
    weekly = df.groupby(["topic_id", "week", "weekday"], as_index=False).views.mean().pivot(index=["topic_id", "week"], columns="weekday", values="views").dropna()
    weekly.columns = ["weekend", "weekday"]
    difference = np.log1p(weekly.weekday) - np.log1p(weekly.weekend)
    observed = float(difference.mean())
    rng = np.random.default_rng(seed)
    # Swap labels inside each week: preserves a weekly temporal block and values.
    simulated = np.array([np.mean(difference.to_numpy() * rng.choice([-1, 1], size=len(difference))) for _ in range(iterations)])
    p_value = (1 + np.sum(np.abs(simulated) >= abs(observed))) / (iterations + 1)
    boot = np.array([rng.choice(difference, size=len(difference), replace=True).mean() for _ in range(iterations)])
    return pd.DataFrame([{"question": "weekday_vs_weekend_log_attention", "method": "within_week_label_permutation", "effect_log_ratio": observed, "ci_low": np.quantile(boot,.025), "ci_high": np.quantile(boot,.975), "p_value": p_value, "n_weekly_pairs": len(difference), "limitation": "Topic-week pairs are repeated and topics are purposively selected; result is descriptive, not population inference."}])


def inject_and_benchmark(frame: pd.DataFrame, seed: int = 20261129) -> pd.DataFrame:
    rng = np.random.default_rng(seed); records=[]
    for topic, g in frame.groupby("topic_id", sort=True):
        values=g.views.to_numpy(dtype=float).copy(); n=len(values); start=365
        spike=start+int(rng.integers(30,90)); shift=start+int(rng.integers(140,200)); labels=np.zeros(n,dtype=bool)
        values[spike] *= 4; labels[spike]=True; values[shift:shift+14] *= 2; labels[shift:shift+14]=True
        altered=g.copy(); altered["views"]=np.rint(values).astype(int); out=_features(altered)
        for method, column in [("zscore","zscore_flag_28"),("robust_zscore","robust_zscore_flag_28"),("percentile","percentile_flag_56"),("seasonal_zscore","seasonal_flag_8"),("isolation_forest","iforest_flag")]:
            flags=out[column].to_numpy(dtype=bool); injected=labels & (np.arange(n)>=start); first=np.where(flags & injected)[0]
            records.append({"topic_id":topic,"method":method,"injected_points":int(injected.sum()),"detected_in_injected_interval":bool(first.size),"first_detection_delay_days":int(first[0]-np.where(injected)[0][0]) if first.size else np.nan,"alerts_outside_injected_evaluation":int((flags & ~labels & (np.arange(n)>=start)).sum()),"seed":seed})
    result=pd.DataFrame(records)
    return result.groupby("method",as_index=False).agg(topics=("topic_id","count"), detection_rate=("detected_in_injected_interval","mean"), median_delay_days=("first_detection_delay_days","median"), alerts_outside_injected_evaluation=("alerts_outside_injected_evaluation","sum"), seed=("seed","first"))


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); db=duckdb.connect(":memory:"); db.register("frame",frame); db.execute("COPY frame TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",[str(path)])
