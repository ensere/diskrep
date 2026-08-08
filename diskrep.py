"""Summarize disk usage for the top-level entries of a directory tree."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Iterable

MB = 1024 * 1024
UNITS = ("B", "KiB", "MiB", "GiB", "TiB")


def human_size(num_bytes: int) -> str:
    """Return a short human readable size such as ``1.4 GiB``."""
    value = float(num_bytes)
    for unit in UNITS:
        if value < 1024 or unit == UNITS[-1]:
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TiB"


def _walk_size(root: Path) -> tuple[int, int]:
    """Return (total bytes, file count) for everything under ``root``."""
    total = 0
    files = 0
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    stack.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
                    files += 1
            except OSError:
                continue
    return total, files


def collect(root: Path, top: int = 15, min_bytes: int = 0) -> list[dict]:
    """Summarize the immediate children of ``root``."""
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    rows: list[dict] = []
    try:
        children = sorted(root.iterdir())
    except OSError:
        children = []
    for child in children:
        if child.is_symlink():
            continue
        try:
            if child.is_file():
                size = child.stat().st_size
                count = 1
            elif child.is_dir():
                size, count = _walk_size(child)
            else:
                continue
        except OSError:
            continue
        if size < min_bytes:
            continue
        rows.append({"name": child.name, "bytes": size, "files": count})
    rows.sort(key=lambda row: (-row["bytes"], row["name"]))
    return rows[:top]


def format_table(rows: list[dict]) -> str:
    """Render rows as a fixed width table."""
    if not rows:
        return "no entries matched the threshold"
    width = max(5, max(len(row["name"]) for row in rows))
    lines = [f"{'entry'.ljust(width)}  {'size':>10}  {'files':>7}"]
    lines.append(f"{'-' * width}  {'-' * 10}  {'-' * 7}")
    for row in rows:
        lines.append(
            f"{row['name'].ljust(width)}  {human_size(row['bytes']):>10}  {row['files']:>7}"
        )
    return "\n".join(lines)


def to_json(root: Path, rows: list[dict]) -> str:
    """Serialize the summary as JSON with byte counts kept as integers."""
    payload = {
        "root": str(Path(root).resolve()),
        "entries": rows,
        "total_bytes": sum(row["bytes"] for row in rows),
    }
    return json.dumps(payload, indent=2, sort_keys=True)


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="diskrep",
        description="Report the biggest top-level entries under a directory.",
    )
    parser.add_argument("root", nargs="?", default=".", help="directory to scan")
    parser.add_argument("--top", type=int, default=15, help="rows to keep (default 15)")
    parser.add_argument(
        "--min-mb",
        type=float,
        default=0.0,
        help="skip entries smaller than this many MiB",
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    if args.top < 1:
        print("diskrep: --top must be at least 1", file=sys.stderr)
        return 2
    if args.min_mb < 0:
        print("diskrep: --min-mb cannot be negative", file=sys.stderr)
        return 2
    min_bytes = int(args.min_mb * MB)
    try:
        rows = collect(Path(args.root), top=args.top, min_bytes=min_bytes)
    except NotADirectoryError:
        print(f"diskrep: not a directory: {args.root}", file=sys.stderr)
        return 1
    if args.json:
        print(to_json(Path(args.root), rows))
    else:
        print(format_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
