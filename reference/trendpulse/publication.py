"""Versioned, checksum-verified snapshots with atomic pointer promotion."""
import hashlib
import json
import os
from pathlib import Path
import shutil
from uuid import uuid4

def publish_snapshot(root: Path, files: dict[str, Path], validate) -> str:
    root.mkdir(parents=True, exist_ok=True)
    version = uuid4().hex
    stage = root / ('.staging-' + version)
    stage.mkdir()
    manifest = {'schema_version': 1, 'version': version, 'files': {}}
    for name, source in sorted(files.items()):
        if Path(name).name != name or name in ('manifest.json', '.', '..'):
            raise ValueError('snapshot names must be simple filenames')
        shutil.copyfile(source, stage / name)
        manifest['files'][name] = hashlib.sha256((stage/name).read_bytes()).hexdigest()
    validate(stage)
    (stage/'manifest.json').write_text(json.dumps(manifest, sort_keys=True), encoding='utf-8')
    os.replace(stage, root/version)
    current = root/'current.json'
    pointer = {'version': version}
    if current.exists():
        pointer['previous_version'] = json.loads(current.read_text())['version']
    temporary = root/f'.pointer-{version}.json'
    temporary.write_text(json.dumps(pointer), encoding='utf-8')
    os.replace(temporary, current)
    return version

def resolve_snapshot(root: Path) -> Path:
    pointer = json.loads((root/'current.json').read_text())
    for version in (pointer['version'], pointer.get('previous_version')):
        if not version or Path(version).name != version:
            continue
        folder = root/version
        try:
            manifest = json.loads((folder/'manifest.json').read_text())
            if all(Path(name).name == name and hashlib.sha256((folder/name).read_bytes()).hexdigest() == digest for name,digest in manifest['files'].items()):
                return folder
        except (OSError, ValueError):
            continue
    raise ValueError('No verified snapshot available')
