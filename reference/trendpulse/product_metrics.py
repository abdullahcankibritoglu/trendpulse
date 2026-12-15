"""Evidence-linked product metrics. No fitted transformations or population claims."""
from __future__ import annotations

import numpy as np
import pandas as pd


def build_product_metrics(frame: pd.DataFrame) -> pd.DataFrame:
    """Daily grain; windows include observed target day, comparators never overlap.

    Momentum = 50 + 50*tanh((log(recent7/previous7) +
    .5*log(recent30/previous30))/(1 + prior56 coefficient of variation)).
    Available only with 60 complete days and previous7 mean >= 100 views.
    This is a bounded descriptive index, never a probability.
    """
    outputs = []
    for _, original in frame.groupby('topic_id', sort=True):
        g = original.copy().sort_values('date_utc').reset_index(drop=True)
        dates = pd.to_datetime(g.date_utc, utc=True)
        if dates.duplicated().any() or not dates.diff().dropna().eq(pd.Timedelta(days=1)).all():
            raise ValueError('Product metrics require unique, contiguous daily observations')
        x = g.views.astype(float)
        if x.isna().any() or (x < 0).any():
            raise ValueError('Missing or negative observations cannot be scored')
        for w in (7, 30):
            current = x.rolling(w, min_periods=w).sum()
            previous = current.shift(w)
            g[f'attention_{w}d'] = current
            g[f'mean_{w}d'] = current / w
            g[f'previous_attention_{w}d'] = previous
            g[f'absolute_change_{w}d'] = current - previous
            g[f'growth_{w}d_pct'] = (current / previous.where(previous > 0) - 1) * 100
        history = x.shift(1).rolling(56, min_periods=56)
        g['prior_volatility_cv'] = history.std() / history.mean().where(history.mean() > 0)
        median = x.shift(1).rolling(28, min_periods=28).median()
        mad = x.shift(1).rolling(28, min_periods=28).apply(lambda a: np.median(np.abs(a - np.median(a))), raw=True)
        g['robust_z'] = (x - median) / (1.4826 * mad.where(mad > 0))
        g['anomaly_direction'] = np.select([g.robust_z.ge(3.5), g.robust_z.le(-3.5), g.robust_z.isna()], ['positive', 'negative', 'unavailable'], default='none')
        above = (x > median).where(median.notna()).astype(float)
        g['persistence_7d'] = above.rolling(7, min_periods=7).mean()
        safe = g.previous_attention_7d.ge(700) & g.growth_30d_pct.notna() & g.prior_volatility_cv.notna()
        growth7 = np.log((g.attention_7d / g.previous_attention_7d).where(g.attention_7d > 0))
        growth30 = np.log((g.attention_30d / g.previous_attention_30d).where(g.attention_30d > 0))
        g['momentum'] = (50 + 50 * np.tanh((growth7 + .5 * growth30) / (1 + g.prior_volatility_cv))).where(safe)
        g['trend_state'] = np.select([
            ~safe | g.momentum.isna(),
            g.robust_z.ge(3.5) & g.persistence_7d.lt(5/7),
            g.growth_7d_pct.ge(25) & g.growth_30d_pct.ge(10) & g.persistence_7d.ge(5/7),
            g.growth_7d_pct.ge(10),
            g.growth_7d_pct.le(-10) & g.growth_30d_pct.lt(0),
            g.growth_7d_pct.le(-10),
        ], ['Insufficient Data','Unusual Spike','Emerging','Rising','Declining','Cooling'], default='Stable')
        g['metric_config_id'] = 'product-v1-w7-w30-prior56-min100'
        outputs.append(g)
    return pd.concat(outputs, ignore_index=True)


def insight(row: dict) -> dict:
    growth = row.get('growth_7d_pct')
    available = growth is not None and np.isfinite(growth)
    return {
        'topic_id': row['topic_id'], 'observation_date': str(row['date_utc'])[:10],
        'finding': (f"Seven-day average attention changed {growth:+.1f}% versus the preceding seven days." if available else 'Insufficient comparable history.'),
        'evidence': {'attention_7d': row.get('attention_7d'), 'previous_attention_7d': row.get('previous_attention_7d'), 'growth_7d_pct': growth if available else None},
        'next_action': 'Review independent event sources and compare persistence before prioritizing market research.',
        'limitation': 'Wikipedia pageviews measure public attention, not unique people, sales, or purchase intent. External event context is unavailable.',
    }
