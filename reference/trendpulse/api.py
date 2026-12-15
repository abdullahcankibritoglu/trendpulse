"""Read only FastAPI service over observed TrendPulse analytics."""
from __future__ import annotations
import csv
from datetime import date, datetime
from io import StringIO
import math
from pathlib import Path
from typing import Any
import duckdb
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

def _clean(v: Any) -> Any:
    if isinstance(v, dict): return {k:_clean(x) for k,x in v.items()}
    if isinstance(v, (list,tuple)): return [_clean(x) for x in v]
    if isinstance(v, (date,datetime)): return v.isoformat()
    if isinstance(v,float) and not math.isfinite(v): return None
    return v

def _rows(db, sql, params=()):
    result=db.execute(sql,list(params)); names=[x[0] for x in result.description]
    return _clean([dict(zip(names,row)) for row in result.fetchall()])

def _db(root):
    path=root/'data/warehouse/trendpulse.duckdb'
    if not path.is_file(): raise FileNotFoundError('Run the data and analytics pipelines first')
    return duckdb.connect(str(path),read_only=True)

def topics(root:Path)->dict:
    with _db(root) as db:
        rows=_rows(db,"""SELECT t.topic_id,t.label,t.category,t.end_views,p.date_utc,p.views,
          p.growth_7d_pct,p.growth_30d_pct,p.momentum,p.trend_state,p.anomaly_direction,p.persistence_7d
          FROM topic_descriptives t JOIN product_metrics p ON p.topic_id=t.topic_id
          QUALIFY row_number() OVER (PARTITION BY t.topic_id ORDER BY p.date_utc DESC)=1 ORDER BY t.label""")
    return {'data':rows,'count':len(rows),'source':'Wikimedia pageviews'}

def topic(root:Path,topic_id:str)->dict:
    with _db(root) as db:
        rows=_rows(db,"""SELECT date_utc,views,attention_7d,previous_attention_7d,attention_30d,growth_7d_pct,
          growth_30d_pct,momentum,trend_state,robust_z,anomaly_direction,persistence_7d,
          source_snapshot_id,source_sha256,input_parquet_sha256
          FROM product_metrics WHERE topic_id=? ORDER BY date_utc""",[topic_id])
    if not rows: raise KeyError(topic_id)
    return {'topic_id':topic_id,'data':rows,'limitation':'Wikipedia pageviews measure attention, not sales or intent.'}

def forecasts(root:Path,topic_id:str,horizon:int)->dict:
    if horizon not in (7,30): raise ValueError('horizon must be 7 or 30')
    paths=sorted((root/'data/analytical').glob('*/forecasts/forecast_paths.parquet'))
    if not paths: raise FileNotFoundError('Run the analytics pipeline first')
    with duckdb.connect(':memory:') as db:
        rows=_rows(db,"""SELECT topic_id,horizon,date_utc,forecast,lower,upper,model,
            training_cutoff,input_sha256 FROM read_parquet(?) WHERE topic_id=? AND horizon=? ORDER BY date_utc""",[str(paths[-1]),topic_id,horizon])
    if not rows: raise KeyError(topic_id)
    return {'data':rows,'horizon':horizon,'limitation':'Empirical intervals have no guaranteed coverage.'}

def health(root:Path)->dict:
    with _db(root) as db:
        rows=_rows(db,"""SELECT count(*) observations,count(DISTINCT topic_id) topics,
            min(date_utc) first_date,max(date_utc) latest_date,
            count(*) FILTER (WHERE views IS NULL) missing_views FROM product_metrics""")
    return {'data':{**rows[0],'source':'Wikimedia pageviews','gdelt_status':'unavailable'}}

def report(root:Path,topic_id:str)->dict:
    row=topic(root,topic_id)['data'][-1]; growth=row['growth_7d_pct']
    finding=(f'Seven-day attention changed {growth:+.1f}% versus the preceding seven days.' if growth is not None else 'Comparable attention is unavailable.')
    return {'data':{'topic_id':topic_id,'observation_date':row['date_utc'],'finding':finding,
      'trend_state':row['trend_state'],'evidence':{k:row[k] for k in ('views','attention_7d','attention_30d','growth_7d_pct','growth_30d_pct','momentum','source_sha256')},
      'next_action':'Verify independent event context and persistence before prioritizing research.',
      'limitation':'Wikipedia pageviews measure attention. External event context, intent and sales are unavailable.'}}

def compare(root:Path,ids:list[str])->dict:
    if len(ids)<2 or len(ids)>4 or len(set(ids))!=len(ids): raise ValueError('Choose 2 to 4 distinct topics')
    return {'data':[{'topic_id':id,'series':topic(root,id)['data']} for id in ids]}

def create_app(root:Path|None=None)->FastAPI:
    base=(root or Path.cwd()).resolve(); app=FastAPI(title='TrendPulse',version='1.0.0')
    app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['GET'],allow_headers=['*'])
    def invoke(fn,*args):
        try:return fn(base,*args)
        except KeyError as exc:raise HTTPException(404,f'Unknown topic: {exc.args[0]}') from exc
        except FileNotFoundError as exc:raise HTTPException(503,str(exc)) from exc
        except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    @app.get('/health')
    @app.get('/api/health')
    def get_health():return invoke(health)
    @app.get('/api/topics')
    def get_topics():return invoke(topics)
    @app.get('/api/topic')
    def get_topic(topic_id:str=Query(min_length=1,max_length=100)):return invoke(topic,topic_id)
    @app.get('/api/forecasts')
    def get_forecasts(topic_id:str=Query(min_length=1),horizon:int=7):return invoke(forecasts,topic_id,horizon)
    @app.get('/api/reports')
    def get_report(topic_id:str=Query(min_length=1)):return invoke(report,topic_id)
    @app.get('/api/compare')
    def get_compare(topic_ids:str):return invoke(compare,[x.strip() for x in topic_ids.split(',')])
    @app.get('/api/export/{topic_id}.csv',response_class=PlainTextResponse)
    def export(topic_id:str):
        rows=invoke(topic,topic_id)['data']; output=StringIO(); writer=csv.DictWriter(output,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
        return PlainTextResponse(output.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="{topic_id}.csv"'})
    frontend=base/'frontend/dist'
    if frontend.is_dir():app.mount('/',StaticFiles(directory=str(frontend),html=True),name='frontend')
    return app

app=create_app()
