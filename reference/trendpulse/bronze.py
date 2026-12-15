"""Discovery and provenance checks for immutable raw snapshots."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any

from .errors import SourceIntegrityError


@dataclass(frozen=True)
class RawAsset:
    topic_id: str
    response_path: str
    metadata_path: str
    sha256: str
    source_url: str | None
    retrieved_at_utc: str | None
    row_count_claimed: int | None


@dataclass(frozen=True)
class Snapshot:
    snapshot_id: str
    root: Path
    start_date: str
    end_date: str
    topic_catalog: list[dict[str, Any]]
    assets: list[RawAsset]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_snapshot(snapshot_dir: Path) -> Snapshot:
    """Discover only final raw responses and prove each response against metadata."""
    run_path = snapshot_dir / "run.json"
    if not run_path.exists():
        raise FileNotFoundError(f"Raw snapshot has no run manifest: {run_path}")
    manifest = json.loads(run_path.read_text(encoding="utf-8"))
    assets: list[RawAsset] = []
    for topic in manifest["topics"]:
        topic_id = topic["id"]
        response = snapshot_dir / topic_id / "pageviews.json"
        metadata = snapshot_dir / topic_id / "pageviews.meta.json"
        if not response.exists() or not metadata.exists():
            raise SourceIntegrityError(f"Missing final response or metadata for topic {topic_id}")
        meta = json.loads(metadata.read_text(encoding="utf-8"))
        observed_hash = sha256_file(response)
        if observed_hash != meta.get("sha256"):
            raise SourceIntegrityError(f"Checksum mismatch for {response}")
        quality = meta.get("quality") or {}
        assets.append(
            RawAsset(
                topic_id=topic_id,
                response_path=str(response.resolve()),
                metadata_path=str(metadata.resolve()),
                sha256=observed_hash,
                source_url=meta.get("final_url") or meta.get("request_url"),
                retrieved_at_utc=meta.get("requested_at_utc"),
                row_count_claimed=quality.get("row_count"),
            )
        )
    return Snapshot(
        snapshot_id=manifest["batch_id"],
        root=snapshot_dir,
        start_date=manifest["start"],
        end_date=manifest["end"],
        topic_catalog=manifest["topics"],
        assets=assets,
    )


def write_source_manifest(snapshot: Snapshot, destination: Path) -> Path:
    """Write a derived manifest; never alter source manifests or raw assets."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "created_at_utc": datetime.now(UTC).isoformat(),
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_root": str(snapshot.root.resolve()),
        "start_date": snapshot.start_date,
        "end_date": snapshot.end_date,
        "assets": [asdict(asset) for asset in snapshot.assets],
    }
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return destination
