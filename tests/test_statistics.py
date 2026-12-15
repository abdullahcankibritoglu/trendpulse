import numpy as np
import pandas as pd
from trendpulse.statistics import _features, inject_and_benchmark


def topic(values): return pd.DataFrame({"topic_id":"x","date_utc":pd.date_range("2024-01-01",periods=len(values),tz="UTC"),"views":values})

def test_historical_baseline_and_future_invariance():
    a=topic(np.arange(1,80)); b=a.copy(); b.loc[70:,"views"]=999999
    fa,fb=_features(a),_features(b)
    assert fa.loc[40,"rolling_median_28"] == fb.loc[40,"rolling_median_28"]
    assert np.isnan(fa.loc[27,"rolling_median_28"])

def test_zero_mad_zero_denominator_and_constant_series_are_undefined_not_flags():
    out=_features(topic(np.ones(80,dtype=int)))
    assert np.isnan(out.loc[40,"robust_zscore_28"])
    assert pd.isna(out.loc[40,"robust_zscore_flag_28"])

def test_synthetic_injection_is_reproducible():
    frame=pd.concat([topic(np.full(730,10)),topic(np.full(730,20)).assign(topic_id="y")])
    assert inject_and_benchmark(frame,7).equals(inject_and_benchmark(frame,7))
