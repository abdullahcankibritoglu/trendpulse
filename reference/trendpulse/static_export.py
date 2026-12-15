"""Export the verified local analytics for no-backend static hosting."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from .api import topics, topic, forecasts, health, report

def run(root:Path)->dict:
    root=root.resolve(); output=root/'frontend/public/data'
    ids=[row['topic_id'] for row in topics(root)['data']]
    if len(ids)!=30: raise ValueError(f'Expected 30 topics; got {len(ids)}')
    payloads={'topics.json':topics(root),'health.json':health(root)}
    for topic_id in ids:
        payloads[f'topics/{topic_id}.json']=topic(root,topic_id)
        payloads[f'reports/{topic_id}.json']=report(root,topic_id)
        for horizon in (7,30): payloads[f'forecasts/{topic_id}-{horizon}.json']=forecasts(root,topic_id,horizon)
    manifest={}
    for name,payload in payloads.items():
        target=output/name; target.parent.mkdir(parents=True,exist_ok=True)
        content=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
        target.write_bytes(content); manifest[name]=hashlib.sha256(content).hexdigest()
    (output/'manifest.json').write_text(json.dumps({'files':manifest,'topics':len(ids),'latest_date':payloads['health.json']['data']['latest_date']},indent=2),encoding='utf-8')
    return {'files':len(payloads),'topics':len(ids),'latest_date':payloads['health.json']['data']['latest_date']}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--project-root',type=Path,default=Path.cwd());args=parser.parse_args();print(run(args.project_root))
if __name__=='__main__':main()
