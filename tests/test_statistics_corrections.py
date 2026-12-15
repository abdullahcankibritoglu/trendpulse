import numpy as np
import pandas as pd
import pytest
from trendpulse.statistics import _features, weekday_weekend_test, inject_and_benchmark


def panel(n=730):
    dates = pd.date_range('2024-01-01', periods=n)
    return pd.DataFrame({'topic_id': 'x', 'date_utc': dates, 'views': 100 + np.arange(n) % 17, 'source_snapshot_id': 'test-source', 'source_sha256': 'fixture'})


def test_calendar_gap_invalidates_baseline_without_imputation():
    frame = panel(90).drop(index=35)
    out = _features(frame)
    assert len(out) == 90
    assert pd.isna(out.loc[35, 'views'])
    assert pd.isna(out.loc[40, 'rolling_mean_28'])
    assert pd.isna(out.loc[40, 'zscore_flag_28'])
    assert out.loc[40, 'zscore_flag_28_status'] == 'undefined_or_incomplete_history'


def test_duplicates_rejected():
    frame = panel(90)
    with pytest.raises(ValueError, match='unique'):
        _features(pd.concat([frame, frame.iloc[:1]]))


def test_all_operational_outputs_future_invariant_and_lineage_retained():
    frame = panel()
    mutated = frame.copy()
    mutated.loc[600:, 'views'] *= 20
    a, b = _features(frame), _features(mutated)
    pd.testing.assert_frame_equal(a.iloc[:600], b.iloc[:600])
    assert a.source_snapshot_id.eq('test-source').all()
    assert a.loc[365, 'iforest_fit_cutoff'] == a.loc[364, 'date_utc']
    assert pd.isna(a.loc[364, 'iforest_flag'])


def test_complete_weeks_only_and_block_sensitivity():
    # Monday start, 20 complete weeks plus 3 trailing days.
    frame = panel(143)
    out = weekday_weekend_test(frame, iterations=100)
    assert out.n_common_weeks.eq(20).all()
    assert set(out.block_weeks) == {2, 4, 8}
    assert out.primary_analysis.sum() == 1
    assert out.equals(weekday_weekend_test(frame, iterations=100))


def test_joint_resampling_does_not_treat_copied_topic_as_independent():
    frame = panel(140)
    duplicate = pd.concat([frame, frame.assign(topic_id='y')])
    a = weekday_weekend_test(frame, iterations=100)
    b = weekday_weekend_test(duplicate, iterations=100)
    np.testing.assert_allclose(a[['effect_log_ratio','ci_low','ci_high','p_value']], b[['effect_log_ratio','ci_low','ci_high','p_value']], atol=1e-12)


def test_benchmark_has_separate_events_and_valid_delay_bounds():
    result = inject_and_benchmark(panel(), seed=7)
    assert set(result.event_type) == {'spike', 'sustained_shift'}
    assert len(result) == 10
    assert result.loc[result.event_type.eq('spike'), 'median_delay_days'].dropna().eq(0).all()
    assert result.loc[result.event_type.eq('sustained_shift'), 'median_delay_days'].dropna().between(0, 13).all()
    assert 'original_alerts_outside_injected_evaluation' in result
