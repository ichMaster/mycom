"""Pilot-driven integration tests for quick search (MC-044, F1.1)."""

from __future__ import annotations

import time

import pytest

from mycom.app import MyComApp

NAMES = ("alpha.txt", "readme.md", "release.txt", "report.pdf", "zeta.txt")


def _fixture(tmp_path):
    root = tmp_path / "qs"
    root.mkdir()
    for name in NAMES:
        (root / name).write_text("x")
    return root


async def _open(pilot, app, root):
    app.active_panel.navigate_to(root)
    await pilot.pause()
    app.active_panel.file_list.select_by_name("alpha.txt")
    await pilot.pause()


def _cursor(app) -> str | None:
    return app.active_panel.file_list.selected_name


def _overlay(app) -> str:
    return str(app.active_panel.quick_search_overlay.content)


@pytest.mark.asyncio
async def test_start_narrow_cycle_and_wrap(tmp_path):
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)

        await pilot.press("alt+r")
        await pilot.pause()
        assert app.active_panel.quick_search_active
        assert _cursor(app) == "readme.md"
        assert _overlay(app) == "Search: r  (3)"
        assert app.active_panel.quick_search_overlay.display

        await pilot.press("e")
        await pilot.pause()
        assert _cursor(app) == "readme.md"
        assert _overlay(app) == "Search: re  (3)"

        await pilot.press("ctrl+enter")
        assert _cursor(app) == "release.txt"
        await pilot.press("ctrl+enter")
        assert _cursor(app) == "report.pdf"
        await pilot.press("ctrl+enter")
        assert _cursor(app) == "readme.md"  # wrapped around

        await pilot.press("l")
        await pilot.pause()
        assert _cursor(app) == "release.txt"
        assert _overlay(app) == "Search: rel  (1)"


@pytest.mark.asyncio
async def test_backspace_shortens_and_empty_pattern_ends(tmp_path):
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)
        path_before = app.active_panel.current_path
        await pilot.press("alt+r", "e", "p")
        await pilot.pause()
        assert _cursor(app) == "report.pdf"
        assert _overlay(app) == "Search: rep  (1)"

        await pilot.press("backspace")
        await pilot.pause()
        assert _overlay(app) == "Search: re  (3)"
        assert _cursor(app) == "report.pdf"  # still a match: stays

        await pilot.press("backspace", "backspace")
        await pilot.pause()
        assert not app.active_panel.quick_search_active
        assert not app.active_panel.quick_search_overlay.display
        assert app.active_panel.current_path == path_before  # Backspace never went up


@pytest.mark.asyncio
async def test_no_match_turns_overlay_red_and_cursor_stays(tmp_path):
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)
        await pilot.press("alt+r", "e", "a")
        await pilot.pause()
        assert _cursor(app) == "readme.md"
        await pilot.press("q")
        await pilot.pause()
        overlay = app.active_panel.quick_search_overlay
        assert overlay.has_class("no-match")
        assert _overlay(app) == "Search: reaq  (0)"
        assert _cursor(app) == "readme.md"

        await pilot.press("backspace")
        await pilot.pause()
        assert not overlay.has_class("no-match")


@pytest.mark.asyncio
async def test_escape_ends_search_and_letters_go_to_command_line(tmp_path):
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)
        await pilot.press("alt+z")
        await pilot.pause()
        assert _cursor(app) == "zeta.txt"

        await pilot.press("escape")
        await pilot.pause()
        assert not app.active_panel.quick_search_active
        assert _cursor(app) == "zeta.txt"

        await pilot.press("x")
        await pilot.pause()
        assert app._command_line.input.value == "x"


@pytest.mark.asyncio
async def test_navigation_key_ends_search_and_does_its_job(tmp_path):
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)
        await pilot.press("alt+r", "e")
        await pilot.pause()
        assert _cursor(app) == "readme.md"

        await pilot.press("down")
        await pilot.pause()
        assert not app.active_panel.quick_search_active
        assert _cursor(app) == "release.txt"

        # Tab ends a search too, and switches panels.
        await pilot.press("alt+a")
        await pilot.pause()
        left = app.active_panel
        await pilot.press("tab")
        await pilot.pause()
        assert not left.quick_search_active
        assert app.active_panel is not left


@pytest.mark.asyncio
async def test_alt_letter_from_an_empty_command_line(tmp_path):
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)
        app._command_line.focus_input()
        await pilot.pause()
        await pilot.press("alt+z")
        await pilot.pause()
        assert app.active_panel.quick_search_active
        assert _cursor(app) == "zeta.txt"


@pytest.mark.asyncio
async def test_ten_thousand_entry_directory(tmp_path, capsys):
    """DoD: Alt+r, e on a 10,000-entry directory; the time is reported."""
    root = tmp_path / "big"
    root.mkdir()
    for i in range(5_000):
        (root / f"ab{i:05d}").touch()
        (root / f"re{i:05d}").touch()

    app = MyComApp()
    async with app.run_test() as pilot:
        app.active_panel.navigate_to(root)
        await pilot.pause()
        start = time.perf_counter()
        await pilot.press("alt+r", "e")
        await pilot.pause()
        elapsed_ms = (time.perf_counter() - start) * 1000
        assert _cursor(app) == "re00000"
        assert app.active_panel.quick_search_match_count == 5_000
        await pilot.press("ctrl+enter")
        assert _cursor(app) == "re00001"
    with capsys.disabled():
        print(f"\n[quick search] Alt+r, e on 10,000 entries (Pilot, 2 keys): {elapsed_ms:.0f} ms")


@pytest.mark.asyncio
async def test_listing_reload_ends_the_search(tmp_path):
    """Code review v1.1, finding 4: match indexes went stale across a reload."""
    root = _fixture(tmp_path)
    app = MyComApp()
    async with app.run_test() as pilot:
        await _open(pilot, app, root)
        await pilot.press("alt+r", "e")
        await pilot.pause()
        assert app.active_panel.quick_search_active

        for name in NAMES:  # the listing shrinks under the search
            (root / name).unlink()
        (root / "only.txt").write_text("x")
        app.active_panel.refresh_listing()
        await pilot.pause()
        assert not app.active_panel.quick_search_active
        assert not app.active_panel.quick_search_overlay.display

        await pilot.press("ctrl+enter")  # harmless now
        await pilot.pause()
        assert app.active_panel.file_list.display_names == ["only.txt"]
