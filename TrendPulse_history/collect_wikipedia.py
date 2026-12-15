"""Raw Wikipedia ingestion only. Does not clean, aggregate, or write SQL."""
import argparse
import hashlib
import json
import math
import os
import time
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote

import httpx

ROOT = Path(__file__).resolve().parent
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


@contextmanager
def single_collector(path):
    """OS lock, automatically released even if the process crashes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Another Wikipedia collector is running in this folder.") from exc
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def retry_seconds(response):
    raw = response.headers.get("retry-after", "") if response is not None else ""
    try:
        return max(0, int(raw))
    except ValueError:
        try:
            moment = parsedate_to_datetime(raw)
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            return max(0, moment.timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 0


class Pacer:
    def __init__(self, path, interval):
        self.path, self.interval = path, interval
        self.state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def wait(self):
        deadline = max(float(self.state.get("next_at", 0)), float(self.state.get("last_response_at", 0)) + self.interval)
        if not math.isfinite(deadline):
            raise ValueError("Invalid Wikipedia rate-limit state.")
        remaining = deadline - time.time()
        if remaining >= 5:
            print(f"WAIT {math.ceil(remaining)}s (saved Wikipedia cooldown)", flush=True)
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                return
            time.sleep(min(30, remaining))

    def mark(self, response, retry):
        now = time.time()
        status = response.status_code if response is not None else None
        delay = max(self.interval, retry_seconds(response))
        streak = int(self.state.get("consecutive_429", 0))
        if status == 429:
            streak += 1
            delay = max(delay, min(1800, 300 * 2 ** min(streak - 1, 10)))
        elif status is not None and 200 <= status < 300:
            streak = 0
        if status is None or status in (500, 502, 503, 504):
            delay = max(delay, 30 * 2 ** retry)
        self.state = {"last_response_at": now, "next_at": now + delay, "consecutive_429": streak}
        save_json(self.path, self.state)


def inspect_payload(raw, start, end):
    """Read-only structural checks. Never repairs or reserializes raw data."""
    value = json.loads(raw)
    if not isinstance(value, dict) or not isinstance(value.get("items"), list):
        raise ValueError("Expected JSON object with an items array")
    rows = value["items"]
    dates, flags = [], []
    articles = set()
    invalid_rows = 0
    zero_count = 0
    for row in rows:
        if not isinstance(row, dict):
            invalid_rows += 1
            continue
        try:
            stamp = datetime.strptime(str(row["timestamp"]), "%Y%m%d%H")
            if stamp.hour != 0:
                raise ValueError("Non-midnight daily timestamp")
            dates.append(stamp.date())
        except (ValueError, KeyError, TypeError):
            invalid_rows += 1
        v = row.get("views")
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            flags.append("invalid_views")
        if v == 0:
            zero_count += 1
        if isinstance(row.get("article"), str):
            articles.add(row["article"])
        if row.get("granularity") != "daily" or row.get("agent") != "user" or row.get("access") != "all-access":
            flags.append("unexpected_dimensions")
    expected = {start + timedelta(days=i) for i in range((end - start).days + 1)}
    missing = sorted(expected - set(dates))
    duplicate = sorted(d for d, n in Counter(dates).items() if n > 1)
    outside = sorted(set(dates) - expected)
    if not rows:
        flags.append("empty_response")
    if missing:
        flags.append("missing_dates")
    if duplicate:
        flags.append("duplicate_dates")
    if outside:
        flags.append("out_of_range_dates")
    if invalid_rows:
        flags.append("malformed_rows")
    return {"row_count": len(rows), "expected_days": len(expected),
            "unique_dates": len(set(dates)), "missing_dates": list(map(str, missing)),
            "duplicate_dates": list(map(str, duplicate)), "out_of_range_dates": list(map(str, outside)),
            "malformed_rows": invalid_rows, "zero_view_rows": zero_count,
            "returned_articles": sorted(articles), "quality_flags": sorted(set(flags))}


def collect_topic(client, pacer, topic, run_dir, start, end):
    folder = run_dir / topic["id"]
    folder.mkdir(parents=True, exist_ok=True)
    target, metadata = folder / "pageviews.json", folder / "pageviews.meta.json"
    if target.exists() and metadata.exists():
        meta = json.loads(metadata.read_text(encoding="utf-8"))
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if meta.get("sha256") != digest:
            raise ValueError(f"Saved raw response changed: {target}. Preserving it; inspect before resuming.")
        print(f"SKIP {topic['id']} ({meta['quality']['row_count']} rows)", flush=True)
        return meta
    if target.exists():
        target.rename(folder / f"pageviews.unverified-{time.time_ns()}.body")
    article = quote(topic["wiki_article"], safe="")
    url = f"{API}/en.wikipedia.org/all-access/user/{article}/daily/{start:%Y%m%d}00/{end:%Y%m%d}00"
    previous = []
    for f in folder.glob("pageviews.attempt*.*"):
        try:
            previous.append(int(f.name.split(".attempt", 1)[1].split(".", 1)[0]))
        except ValueError:
            pass
    offset = max(previous, default=0)
    for retry in range(3):
        attempt = offset + retry + 1
        pacer.wait()
        response, error, quality = None, None, None
        started = datetime.now(timezone.utc).isoformat()
        try:
            response = client.get(url)
            response.raise_for_status()
            quality = inspect_payload(response.content, start, end)
        except (httpx.HTTPError, ValueError) as exc:
            error = str(exc)
        finally:
            pacer.mark(response, retry)
        meta = {"topic": topic, "requested_at_utc": started, "request_url": url,
                "final_url": str(response.url) if response is not None else None,
                "start": str(start), "end": str(end), "attempt": attempt,
                "status_code": response.status_code if response is not None else None,
                "content_type": response.headers.get("content-type") if response is not None else None,
                "retry_after": response.headers.get("retry-after") if response is not None else None,
                "sha256": hashlib.sha256(response.content).hexdigest() if response is not None else None,
                "quality": quality, "error": error}
        if response is not None:
            (folder / f"pageviews.attempt{attempt}.body").write_bytes(response.content)
        save_json(folder / f"pageviews.attempt{attempt}.meta.json", meta)
        if error is None:
            tmp = folder / "pageviews.json.tmp"
            tmp.write_bytes(response.content)
            tmp.replace(target)
            save_json(metadata, meta)
            suffix = f"; FLAGS {','.join(quality['quality_flags'])}" if quality['quality_flags'] else ""
            print(f"OK {topic['id']}: {quality['row_count']}/{quality['expected_days']} rows{suffix}", flush=True)
            return meta
        print(f"ERROR {topic['id']} attempt {attempt}: {error}", flush=True)
        if meta["status_code"] == 429:
            print("PAUSED: Wikipedia cooldown saved. Run the same command later.", flush=True)
            return meta
        if meta["status_code"] not in (None, 200, 500, 502, 503, 504):
            return meta
    return meta


def run(args, client):
    topics = json.loads((ROOT / "topics_wikipedia_30.json").read_text(encoding="utf-8"))
    ids = [t["id"] for t in topics]
    if len(ids) != len(set(ids)) or any(not s or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_" for c in s) for s in ids):
        raise ValueError("Topic IDs must be unique lowercase letters, digits, or underscores.")
    end = date.fromisoformat(args.end)
    start = end - timedelta(days=args.days - 1)
    if start < date(2015, 7, 1) or end >= datetime.now(timezone.utc).date():
        raise ValueError("Use complete UTC days between 2015-07-01 and yesterday.")
    catalog_hash = hashlib.sha256(json.dumps(topics, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    batch_id = f"{start:%Y%m%d}_{end:%Y%m%d}_{catalog_hash}"
    run_dir = ROOT / "data" / "raw" / "wikimedia_history" / batch_id
    with single_collector(ROOT / "data" / "wikipedia_collector.lock"):
        manifest = run_dir / "run.json"
        if not manifest.exists():
            save_json(manifest, {"created_at_utc": datetime.now(timezone.utc).isoformat(),
                                "batch_id": batch_id, "start": str(start), "end": str(end),
                                "days": args.days, "topics": topics, "source": API,
                                "project": "en.wikipedia.org", "access": "all-access", "agent": "user",
                                "selection_note": "Purposive pilot catalog chosen in November 2026; not a random historical sample. Exact article titles only; redirects are not summed."})
        pacer = Pacer(ROOT / "data" / "wikipedia_rate_limit.json", args.interval)
        print(f"BATCH {batch_id}: {len(topics)} topics x {args.days} days; {start} to {end}", flush=True)
        results = []
        for i, topic in enumerate(topics, 1):
            print(f"[{i}/{len(topics)}] {topic['label']}", flush=True)
            result = collect_topic(client, pacer, topic, run_dir, start, end)
            results.append(result)
            summary = {"batch_id": batch_id, "start": str(start), "end": str(end),
                       "planned_topics": len(topics), "checked_topics": len(results),
                       "received_topics": sum(r['error'] is None for r in results),
                       "flagged_topics": sum(bool(r['quality'] and r['quality']['quality_flags']) for r in results),
                       "received_rows": sum(r['quality']['row_count'] for r in results if r['quality']),
                       "failed_topics": [r['topic']['id'] for r in results if r['error']],
                       "unvisited_topics": ids[len(results):],
                       "topics": [{"id": r['topic']['id'], "status_code": r['status_code'], "quality": r['quality'], "error": r['error']} for r in results]}
            save_json(run_dir / "collection_summary.json", summary)
            if result["status_code"] == 429:
                return 2
        print(f"DONE: {summary['received_topics']}/{len(topics)} responses; {summary['received_rows']} rows; {summary['flagged_topics']} flagged topics", flush=True)
        print(f"RAW DIRECTORY: {run_dir}", flush=True)
        return int(bool(summary['failed_topics']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contact", required=True)
    parser.add_argument("--days", type=int, default=730)
    parser.add_argument("--end", default="2026-11-21", help="Last complete UTC day; explicitly change for a new snapshot")
    parser.add_argument("--interval", type=float, default=2)
    args = parser.parse_args()
    if args.days < 1 or not math.isfinite(args.interval) or args.interval < 1:
        parser.error("--days must be positive; --interval must be finite and at least 1")
    with httpx.Client(timeout=90, follow_redirects=True, headers={"User-Agent": f"TrendPulse/0.4 ({args.contact}) httpx", "Accept": "application/json"}) as client:
        return run(args, client)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped. Repeat the same command to resume; completed raw responses are preserved.", flush=True)
        raise SystemExit(130)
