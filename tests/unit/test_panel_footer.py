"""Tests for the panel footer: MC-018 (v0.2) and its real data, MC-045 (F1.5)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from mycom.app import MyComApp
from mycom.panels.footer import (
    DiskSpace,
    Totals,
    disk_space,
    format_footer,
    free_text,
    listing_totals,
    totals_text,
)
from mycom.utils.fs import FileEntry, format_size

GB = 1024**3
DISK = DiskSpace(free=12 * GB, total=465 * GB)


def _entry(name: str, size: int = 0, is_dir: bool = False) -> FileEntry:
    return FileEntry(
        name=name, path=Path(name), is_dir=is_dir, is_symlink=False, size=size,
        modified=0, permissions=0,
    )


# --- formatter (pure) ------------------------------------------------------------


def test_listing_totals_counts_files_and_dirs_and_sums_file_sizes():
    totals = listing_totals([_entry("a", 100), _entry("b", 300), _entry("d", 4096, is_dir=True)])
    assert totals == Totals(files=2, dirs=1, bytes=400)


def test_totals_text_plural_and_singular():
    assert totals_text(Totals(128, 14, int(2.3 * GB))) == "128 files, 14 dirs, 2.3 GB"
    assert totals_text(Totals(1, 1, 10)) == "1 file, 1 dir, 10 B"
    assert totals_text(Totals(0, 0, 0)) == "0 files, 0 dirs, 0 B"


def test_free_text_and_os_error_fallback():
    assert free_text(DISK) == "12.0 GB free of 465.0 GB"
    assert free_text(None) == "? free"


def test_footer_without_selection():
    assert format_footer(Totals(2, 1, 2048), DISK) == (
        "2 files, 1 dir, 2.0 KB  12.0 GB free of 465.0 GB"
    )


def test_footer_with_selection_and_cursor_name():
    text = format_footer(
        Totals(2, 1, 2048), DISK, selected_count=2, selected_bytes=2048, cursor_name="a.txt"
    )
    assert text == "2 files, 1 dir, 2.0 KB  2 selected (2.0 KB)  a.txt  12.0 GB free of 465.0 GB"


def test_footer_only_dirs_and_empty_listing():
    assert format_footer(Totals(0, 3, 0), None).startswith("0 files, 3 dirs, 0 B  ? free")
    assert format_footer(Totals(0, 0, 0), DISK) == "0 files, 0 dirs, 0 B  12.0 GB free of 465.0 GB"


def test_narrow_widths_shrink_in_order():
    """Name, "of <total>", the totals' size, the totals, the selection; free stays."""
    kwargs = {"selected_count": 2, "selected_bytes": 2048, "cursor_name": "a-long-name.txt"}
    t = Totals(2, 1, 2048)
    totals = "2 files, 1 dir, 2.0 KB"
    selection = "2 selected (2.0 KB)"
    free = "12.0 GB free of 465.0 GB"
    compact = "12.0 GB free"

    full = format_footer(t, DISK, **kwargs)
    assert format_footer(t, DISK, width=len(full), **kwargs) == full
    steps = [
        f"{totals}  {selection}  {free}",
        f"{totals}  {selection}  {compact}",
        f"2 files, 1 dir  {selection}  {compact}",
        f"{selection}  {compact}",
        compact,
    ]
    previous = full
    for expected in steps:
        assert format_footer(t, DISK, width=len(previous) - 1, **kwargs) == expected
        previous = expected
    assert format_footer(t, DISK, width=5, **kwargs) == compact[:5]


def test_eighty_column_panel_keeps_totals_and_free_space():
    # An 80-column terminal gives each panel a footer of about 38 columns.
    text = format_footer(Totals(128, 14, int(2.3 * GB)), DISK, cursor_name="readme.md", width=38)
    assert text == "128 files, 14 dirs  12.0 GB free"


def test_disk_space_matches_shutil_disk_usage(tmp_path):
    """`df` reads the same statvfs figures shutil.disk_usage does."""
    usage = shutil.disk_usage(tmp_path)
    disk = disk_space(tmp_path)
    assert disk is not None
    assert disk.total == usage.total
    # Free space can move between the two calls; within one formatted unit.
    assert format_size(disk.total) == format_size(usage.total)
    assert abs(disk.free - usage.free) < 64 * 1024**2


def test_disk_space_os_error_returns_none(tmp_path):
    assert disk_space(tmp_path / "missing" / "deeper") is None


# --- panel (Pilot) ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_footer_shows_totals_and_free_space_in_both_panels(tmp_path):
    # A subdirectory, not tmp_path itself — conftest's autouse fixtures put
    # mycom.log / state.db in tmp_path, which would inflate the counts.
    content_dir = tmp_path / "content"
    content_dir.mkdir()
    (content_dir / "a.txt").write_bytes(b"x" * 1024)
    (content_dir / "b.txt").write_bytes(b"x" * 1024)
    (content_dir / "sub").mkdir()

    app = MyComApp()
    async with app.run_test(size=(200, 30)) as pilot:
        for panel in (app.active_panel, app.inactive_panel):
            panel.navigate_to(content_dir)
        await pilot.pause()
        expected_free = free_text(disk_space(content_dir)).split(" free")[0]
        for panel in (app.active_panel, app.inactive_panel):
            text = panel.footer_text
            assert text.startswith("2 files, 1 dir, 2.0 KB")
            assert f"{expected_free} free of " in text


@pytest.mark.asyncio
async def test_footer_includes_cursor_name(tmp_path):
    content_dir = tmp_path / "content"
    content_dir.mkdir()
    (content_dir / "only.txt").touch()

    app = MyComApp()
    async with app.run_test(size=(200, 30)) as pilot:
        app.active_panel.navigate_to(content_dir)
        await pilot.pause()
        app.active_panel.file_list.select_by_name("only.txt")
        await pilot.pause()
        assert "only.txt" in app.active_panel.footer_text


@pytest.mark.asyncio
async def test_footer_updates_after_f7_and_selection(tmp_path):
    content_dir = tmp_path / "content"
    content_dir.mkdir()
    (content_dir / "a.txt").write_bytes(b"x" * 1024)

    app = MyComApp()
    async with app.run_test(size=(200, 30)) as pilot:
        panel = app.active_panel
        panel.navigate_to(content_dir)
        await pilot.pause()
        assert panel.footer_text.startswith("1 file, 0 dirs")

        await pilot.press("f7")
        await pilot.pause()
        app.screen.query_one("#input").value = "newdir"
        await pilot.press("enter")
        await pilot.pause()
        assert panel.footer_text.startswith("1 file, 1 dir")

        panel.file_list.select_by_name("a.txt")
        await pilot.press("insert")
        await pilot.pause()
        assert "1 selected (1.0 KB)" in panel.footer_text


@pytest.mark.asyncio
async def test_narrow_terminal_drops_totals_before_free_space(tmp_path):
    content_dir = tmp_path / "content"
    content_dir.mkdir()
    (content_dir / "a-file-with-a-long-name.txt").touch()

    app = MyComApp()
    async with app.run_test(size=(50, 24)) as pilot:
        panel = app.active_panel
        panel.navigate_to(content_dir)
        await pilot.pause()
        text = panel.footer_text
        assert " free" in text
        assert "1 file" not in text  # totals went before the free space
        assert len(text) <= panel._footer.size.width


def test_width_is_measured_in_terminal_cells():
    """Code review v1.1, finding 3: a wide-character name pushed free space off."""
    from rich.cells import cell_len

    name = "日本語のファイル名.txt"  # 9 wide characters + ".txt" = 22 cells, 13 code points
    totals = Totals(1, 0, 10)
    fits_by_len = len(f"1 file, 0 dirs, 10 B  {name}  12.0 GB free of 465.0 GB")
    text = format_footer(totals, DISK, cursor_name=name, width=fits_by_len)
    assert cell_len(text) <= fits_by_len
    assert name not in text  # the name went first
    assert text.endswith("12.0 GB free of 465.0 GB")
