"""CLI for append-only, incremental Wikimedia source collection."""
from __future__ import annotations

import argparse
from datetime import date, datetime, UTC
import json
import logging
from pathlib import Path
import time

import httpx

from .wikimedia import collect_incremental_topic


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--raw-directory", type=Path, required=True, help="A new immutable snapshot directory")
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--contact", required=True)
    parser.add_argument("--interval", type=float, default=2.0)
    args = parser.parse_args()
    if args.end < args.start or args.interval < 1:
        parser.error("end must not precede start; interval must be at least one second")
    topics = json.loads(args.catalog.read_text(encoding="utf-8"))
    if args.end >= datetime.now(UTC).date():
        parser.error('Only complete past UTC days may be requested')
    manifest = args.raw_directory / "run.json"
    if manifest.exists():
        saved = json.loads(manifest.read_text(encoding='utf-8'))
        if saved['start'] != str(args.start) or saved['end'] != str(args.end) or saved['topics'] != topics:
            parser.error('Existing snapshot manifest differs; choose a new raw directory')
    if not manifest.exists():
        args.raw_directory.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"batch_id": args.raw_directory.name, "start": str(args.start), "end": str(args.end), "topics": topics, "source": "wikimedia_pageviews", "created_at_utc": datetime.now(UTC).isoformat()}, indent=2), encoding="utf-8")
    logger = logging.getLogger("trendpulse.wikimedia")
    logger.setLevel(logging.INFO)
    logger.addHandler(logging.StreamHandler())
    outcomes = []
    with httpx.Client(timeout=90, headers={"User-Agent": f"TrendPulse/0.2 ({args.contact})", "Accept": "application/json"}, follow_redirects=True) as client:
        for position, topic in enumerate(topics):
            if position:
                time.sleep(args.interval)
            outcomes.append(collect_incremental_topic(client, raw_root=args.raw_directory, checkpoint_path=args.checkpoint, topic=topic, start=args.start, end=args.end, logger=logger, min_interval_seconds=args.interval))
    print(json.dumps([outcome.__dict__ for outcome in outcomes], indent=2))
    return int(any(outcome.status == "failed" for outcome in outcomes))


if __name__ == "__main__":
    raise SystemExit(main())
