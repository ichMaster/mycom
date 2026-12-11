"""Panel footer text (F1.5): listing totals, selection summary, free space.

Pure formatting — the panel passes in what it knows; the only disk query,
`disk_space`, is called by the panel on a listing refresh, not per keystroke.
"""

from __future__ import annotations

import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from rich.cells import cell_len, set_cell_size

from mycom.utils.fs import FileEntry, format_size

SEPARATOR = "  "


@dataclass(frozen=True)
class Totals:
    files: int
    dirs: int
    bytes: int  # files only


@dataclass(frozen=True)
class DiskSpace:
    free: int
    total: int


def listing_totals(entries: Iterable[FileEntry]) -> Totals:
    files = dirs = size = 0
    for entry in entries:
        if entry.is_dir:
            dirs += 1
        else:
            files += 1
            size += entry.size
    return Totals(files=files, dirs=dirs, bytes=size)


def disk_space(path: Path) -> DiskSpace | None:
    """Free/total bytes of the volume holding `path` (what `df` reports), or
    `None` if it can't be read."""
    try:
        usage = shutil.disk_usage(path)
    except OSError:
        return None
    return DiskSpace(free=usage.free, total=usage.total)


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def totals_text(totals: Totals, *, compact: bool = False) -> str:
    counts = f"{_plural(totals.files, 'file')}, {_plural(totals.dirs, 'dir')}"
    return counts if compact else f"{counts}, {format_size(totals.bytes)}"


def selection_text(count: int, size: int) -> str:
    return f"{count} selected ({format_size(size)})"


def free_text(disk: DiskSpace | None, *, compact: bool = False) -> str:
    if disk is None:
        return "? free"
    if compact:
        return f"{format_size(disk.free)} free"
    return f"{format_size(disk.free)} free of {format_size(disk.total)}"


def format_footer(
    totals: Totals,
    disk: DiskSpace | None,
    *,
    selected_count: int = 0,
    selected_bytes: int = 0,
    cursor_name: str | None = None,
    width: int | None = None,
) -> str:
    """`128 files, 14 dirs, 2.3 GB  3 selected (1.2 MB)  name  12.3 GB free of 465.6 GB`.

    The selection part appears only when something is selected. `width` is in
    terminal cells (a CJK character takes two). When `width`
    is given and the text is longer, it shrinks step by step: the cursor name
    drops out, the free space loses its "of <total>", the totals lose their
    size, the totals drop out, then the selection summary; the free space
    itself stays (cut to fit). At 80 columns a panel keeps its file and
    directory counts and its free space.
    """
    parts: dict[str, str] = {"totals": totals_text(totals)}
    if selected_count:
        parts["selection"] = selection_text(selected_count, selected_bytes)
    if cursor_name:
        parts["name"] = cursor_name
    parts["free"] = free_text(disk)

    def joined() -> str:
        return SEPARATOR.join(parts.values())

    if width:
        for step in ("name", "compact-free", "compact-totals", "totals", "selection"):
            if cell_len(joined()) <= width:
                break
            if step == "compact-free":
                parts["free"] = free_text(disk, compact=True)
            elif step == "compact-totals":
                parts["totals"] = totals_text(totals, compact=True)
            else:
                parts.pop(step, None)
    text = joined()
    if width and cell_len(text) > width:
        text = set_cell_size(text, width)
    return text
