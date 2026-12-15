"""Small dependency-free read API for the published analytical snapshot."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import duckdb

class TrendPulseHandler(BaseHTTPRequestHandler):
    root: Path = Path.cwd()
    def _send(self, payload, status=200):
        body=json.dumps(payload, default=str).encode(); self.send_response(status)
        self.send_header('Content-Type','application/json'); self.send_header('Access-Control-Allow-Origin','*'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path=urlparse(self.path); qs=parse_qs(path.query)
        if path.path == '/health': return self._send({'status':'ok','service':'trendpulse-api','evidence':'Wikipedia pageviews only'})
        db_path=self.root/'data/warehouse/trendpulse.duckdb'
        if not db_path.exists(): return self._send({'error':'warehouse_not_published'},503)
        try:
            with duckdb.connect(str(db_path), read_only=True) as db:
                if path.path == '/api/topics':
                    rows=db.execute('select topic_id, label, category, end_views, pct_change_start_end from topic_descriptives order by topic_id').fetchdf().to_dict('records')
                    return self._send({'data':rows,'source':'topic_descriptives'})
                if path.path == '/api/topic':
                    topic=qs.get('topic_id',[None])[0]
                    if not topic: return self._send({'error':'topic_id_required'},400)
                    rows=db.execute('select * from product_metrics where topic_id = ? order by date_utc', [topic]).fetchdf().tail(120).to_dict('records')
                    return self._send({'topic_id':topic,'data':rows,'limitation':'Attention is not intent or sales.'})
                return self._send({'error':'not_found'},404)
        except Exception as exc: return self._send({'error':str(exc)},500)
    def log_message(self, *_): pass

def serve(root: Path, host='127.0.0.1', port=8000):
    TrendPulseHandler.root=root.resolve(); server=ThreadingHTTPServer((host,port),TrendPulseHandler); print(f'TrendPulse API listening on http://{host}:{port}'); server.serve_forever()

if __name__=='__main__': serve(Path.cwd())
