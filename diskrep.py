"""Summarize disk usage for the top-level entries of a directory tree."""

from __future__ import annotations

import os
from pathlib import Path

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
