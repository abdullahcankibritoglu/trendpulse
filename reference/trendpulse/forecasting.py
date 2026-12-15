"""CPU-only rolling-origin model selection and untouched temporal holdout."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

MODELS = ('naive', 'seasonal_naive', 'mean28', 'ridge')


def forecast(history, horizon, model):
    x = np.asarray(history, dtype=float)
    if len(x) < 90 or not np.isfinite(x).all() or (x < 0).any():
        raise ValueError('Need at least 90 valid daily observations')
    if model == 'naive': return np.repeat(x[-1], horizon)
    if model == 'seasonal_naive': return np.resize(x[-7:], horizon)
    if model == 'mean28': return np.repeat(x[-28:].mean(), horizon)
    if model != 'ridge': raise ValueError('Unknown model')
    # One-step labels stop at the last available day; recursive inference consumes
    # predictions, never actual values from the forecast horizon.
    z = np.log1p(x)
    features = np.array([z[i-28:i] for i in range(28,len(z))])
    estimator = make_pipeline(StandardScaler(), Ridge(alpha=100.0))
    estimator.fit(features, z[28:])
    path = list(z)
    for _ in range(horizon):
        value = float(estimator.predict(np.asarray(path[-28:]).reshape(1,-1))[0])
        path.append(float(np.clip(value, 0, np.log1p(max(x.max()*10,1)))))
    return np.maximum(0, np.expm1(path[-horizon:]))


def metrics(actual, predicted, scale):
    a, p = np.asarray(actual), np.asarray(predicted)
    error = p-a
    return {'mae':float(np.abs(error).mean()), 'rmse':float(np.sqrt((error**2).mean())),
            'wape':float(np.abs(error).sum()/a.sum()) if a.sum()>0 else None,
            'mase':float(np.abs(error).mean()/scale) if scale>0 else None,
            'bias':float(error.mean())}


def evaluate_topic(values, horizon):
    """First 60% training, next 20% selection, last 20% untouched holdout.

    Nonoverlapping horizon-sized origins; each prediction sees only its prefix.
    Select by validation MAE; heldout results never select a model or interval.
    """
    x=np.asarray(values,dtype=float); n=len(x)
    train_end, test_start=int(.6*n), int(.8*n)
    if train_end < 90 or test_start-train_end < 3*horizon or n-test_start < 3*horizon:
        raise ValueError('Insufficient temporal validation/holdout windows')
    scale=float(np.abs(x[7:train_end]-x[:train_end-7]).mean())
    validation=[]; residuals={}; scores={}
    for model in MODELS:
        actual=[]; predictions=[]; errors=[]
        for cutoff in range(train_end,test_start-horizon+1,horizon):
            prediction=forecast(x[:cutoff],horizon,model)
            target=x[cutoff:cutoff+horizon]
            actual.extend(target); predictions.extend(prediction); errors.append(np.abs(target-prediction))
        result=metrics(actual,predictions,scale); scores[model]=result['mae']; residuals[model]=np.asarray(errors)
        validation.append({'model':model, **result, 'origins':len(errors)})
    selected=min(MODELS,key=lambda m:scores[m])
    # Empirical 90th absolute residual quantile by lead. No nominal guarantee.
    widths=np.quantile(residuals[selected],.9,axis=0,method='higher')
    actual=[]; predictions=[]; covered=[]; interval_widths=[]; origin_rows=[]
    for cutoff in range(test_start,n-horizon+1,horizon):
        predicted=forecast(x[:cutoff],horizon,selected); target=x[cutoff:cutoff+horizon]
        low=np.maximum(0,predicted-widths); high=predicted+widths
        actual.extend(target); predictions.extend(predicted); covered.extend((target>=low)&(target<=high)); interval_widths.extend(high-low)
        origin_rows.append({'cutoff_index':cutoff,'last_training_label_index':cutoff-1,'target_end_index':cutoff+horizon-1})
    predicted=forecast(x,horizon,selected)
    return {'selected_model':selected,'horizon':horizon,'train_end_index_exclusive':train_end,'holdout_start_index':test_start,
            'validation':validation,'holdout':{**metrics(actual,predictions,scale),'interval_coverage':float(np.mean(covered)),'mean_interval_width':float(np.mean(interval_widths)),'origins':len(origin_rows)},
            'holdout_origins':origin_rows,'forecast':predicted.tolist(),'lower':np.maximum(0,predicted-widths).tolist(),'upper':(predicted+widths).tolist(),
            'interval_method':'validation-only per-lead absolute residual q90; empirical, no coverage guarantee'}


def run(source: Path, output: Path):
    with duckdb.connect() as db: frame=db.execute('select * from read_parquet(?) order by topic_id,date_utc',[str(source)]).df()
    results=[]; paths=[]
    for topic,g in frame.groupby('topic_id',sort=True):
        dates=pd.to_datetime(g.date_utc)
        if dates.duplicated().any() or not dates.diff().dropna().eq(pd.Timedelta(days=1)).all(): raise ValueError('Forecast needs complete daily calendar')
        for horizon in (7,30):
            result=evaluate_topic(g.views,horizon)
            result.update(topic_id=topic,training_cutoff=str(dates.max().date()),input_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
            for i,(point,low,high) in enumerate(zip(result['forecast'],result['lower'],result['upper'])):
                paths.append({'topic_id':topic,'horizon':horizon,'date_utc':dates.max()+pd.Timedelta(days=i+1),'forecast':point,'lower':low,'upper':high,'model':result['selected_model'],'training_cutoff':dates.max(),'input_sha256':result['input_sha256']})
            results.append(result)
    output.mkdir(parents=True,exist_ok=True)
    (output/'forecast_evaluation.json').write_text(json.dumps({'config_id':'forecast-v1-60-20-20-ridge100','generated_at_utc':datetime.now(UTC).isoformat(),'results':results},indent=2),encoding='utf-8')
    with duckdb.connect() as db:
        table=pd.DataFrame(paths); db.register('forecast_paths',table); db.execute('copy forecast_paths to ? (format parquet)',[str(output/'forecast_paths.parquet')])
    return {'topic_horizon_evaluations':len(results),'forecast_rows':len(paths),'selected_models':pd.Series([r['selected_model'] for r in results]).value_counts().to_dict()}

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--source',type=Path,required=True); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); print(run(args.source,args.output))
