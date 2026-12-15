"""Generate and validate isolated Gate B Academy workspaces."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def init(lesson: str, destination: Path) -> None:
    source = ROOT / "lessons" / lesson
    if not source.is_dir():
        raise SystemExit(f"Unknown lesson: {lesson}")
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(f"Destination must be empty: {destination}")
    destination.mkdir(parents=True, exist_ok=True)
    for path in source.iterdir():
        if path.name != "solution.py":
            target = destination / path.name
            if path.is_dir():
                shutil.copytree(path, target)
            else:
                shutil.copy2(path, target)
    print(f"Created {lesson} at {destination}")


def validate(workspace: Path) -> int:
    result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=workspace)
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("init")
    create.add_argument("--lesson", required=True)
    create.add_argument("--destination", required=True, type=Path)
    check = commands.add_parser("validate")
    check.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "init":
        init(args.lesson, args.destination)
        return 0
    return validate(args.workspace)


if __name__ == "__main__":
    raise SystemExit(main())
