#!/usr/bin/env python3
"""Clean a mark-bili-down output directory while keeping the final note."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def step(message: str) -> None:
    print(f"[mark-bili-down] {message}", flush=True)


def is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Remove intermediate mark-bili-down artifacts.")
    parser.add_argument("--work-dir", required=True, help="Video output directory to clean.")
    parser.add_argument("--keep-file", required=True, help="Final Markdown file to preserve.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    work_dir = Path(args.work_dir).expanduser().resolve()
    if not work_dir.is_dir():
        raise SystemExit(f"Work directory is not a directory: {work_dir}")

    keep_path = (work_dir / args.keep_file).resolve()
    if not keep_path.is_file():
        raise SystemExit(f"Refusing to clean because keep file does not exist: {keep_path}")
    if not is_relative_to(keep_path, work_dir):
        raise SystemExit(f"Refusing to keep a path outside work directory: {keep_path}")

    for item in work_dir.iterdir():
        if item.resolve() == keep_path:
            continue
        resolved = item.resolve()
        if not is_relative_to(resolved, work_dir):
            raise SystemExit(f"Refusing to remove a path outside work directory: {resolved}")

        step(f"Removing intermediate artifact: {item.name}")
        if item.is_dir() and not item.is_symlink():
            shutil.rmtree(item)
        else:
            item.unlink()

    step(f"Cleaned output directory. Kept only {args.keep_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
