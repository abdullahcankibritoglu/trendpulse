"""Run Gate C analyses from verified Silver Parquet; never writes raw data."""
from __future__ import annotations
import argparse
from pathlib import Path
import duckdb
from .statistics import build_features, eda_tables, inject_and_benchmark, load_pageviews, weekday_weekend_test, write_parquet
from .product_metrics import build_product_metrics
from .forecasting import run as run_forecasts


def run(root: Path) -> dict:
    snapshot="20241122_20261121_b2dbd7c55c69"; silver=root/"data/processed/silver"/snapshot/"pageviews.parquet"; out=root/"data/analytical"/snapshot
    frame=load_pageviews(silver); features=build_features(frame); topic, category, correlation, seasonality=eda_tables(frame,root/"TrendPulse_history/topics_wikipedia_30.json")
    hypothesis=weekday_weekend_test(frame); benchmark=inject_and_benchmark(frame)
    product=build_product_metrics(frame)
    outputs={"statistical_intelligence":features,"topic_descriptives":topic,"category_descriptives":category,"spearman_correlations":correlation,"seasonality_autocorrelation":seasonality,"hypothesis_tests":hypothesis,"synthetic_benchmark":benchmark,"product_metrics":product}
    for name, table in outputs.items(): write_parquet(table,out/f"{name}.parquet")
    forecast_summary=run_forecasts(silver, out/"forecasts")
    db=duckdb.connect(str(root/"data/warehouse/trendpulse.duckdb"))
    for name in outputs: db.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_parquet(?)",[str(out/f"{name}.parquet")])
    cases={}
    for name in ("nvidia","minecraft","interstellar"):
        subset=features[features.topic_id.eq(name)].copy(); subset["methods"]=subset[["zscore_flag_28","robust_zscore_flag_28","percentile_flag_56","seasonal_flag_8","iforest_flag"]].fillna(False).astype(int).sum(axis=1)
        cases[name]=subset.nlargest(5,"methods")[["date_utc","views","interest_ratio_28","zscore_28","robust_zscore_28","seasonal_zscore_8","methods"]].astype(str).to_dict("records")
    db.close(); return {"rows":len(features),"outputs":list(outputs),"benchmark":benchmark.to_dict("records"),"hypothesis":hypothesis.to_dict("records"),"forecast":forecast_summary,"cases":cases}


def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--project-root",type=Path,default=Path.cwd()); a=p.parse_args(); print(run(a.project_root.resolve())); return 0
if __name__=="__main__": raise SystemExit(main())
