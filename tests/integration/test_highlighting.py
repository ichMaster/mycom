"""Pilot-driven integration tests for highlighting groups (MC-043, F1.2)."""

from __future__ import annotations

import os

import pytest

from mycom.app import MyComApp
from mycom.theme import HIGHLIGHT_STYLES, SELECTED_FG
from mycom.widgets.dialog import InputDialog

pytestmark = pytest.mark.skipif(os.name == "nt", reason="symlinks and modes are POSIX here")

# Fixture entry -> expected (normal, selected) theme keys with the shipped rules.
EXPECTED = {
    "src": ("hl-dir", "hl-dir-selected"),
    "run.sh": ("hl-exec", "hl-exec-selected"),
    "backup.tar.gz": ("hl-archive", "hl-archive-selected"),
    "notes.bak": ("hl-temp", "hl-temp-selected"),
    ".env": ("hl-hidden", "hl-hidden-selected"),
    "dangling": ("hl-broken", "hl-broken-selected"),
}
PLAIN = "readme.md"


def _make_fixture(root):
    (root / "src").mkdir()
    (root / "run.sh").write_text("#!/bin/sh\n")
    (root / "run.sh").chmod(0o755)
    (root / "backup.tar.gz").write_bytes(b"x")
    (root / "notes.bak").write_text("x")
    (root / ".env").write_text("x")
    (root / "dangling").symlink_to(root / "missing")
    (root / PLAIN).write_text("x")


def _name_style(panel, name: str) -> str:
    cell = panel.file_list.get_cell(name, "name")
    assert cell.plain == name
    return str(cell.style)


@pytest.mark.asyncio
async def test_shipped_rules_colour_both_panels_selected_and_unselected(tmp_path):
    root = tmp_path / "fixture"
    root.mkdir()
    _make_fixture(root)

    app = MyComApp()
    async with app.run_test() as pilot:
        for panel in (app.active_panel, app.inactive_panel):
            panel.set_show_hidden(True)
            panel.navigate_to(root)
        await pilot.pause()

        for panel in (app.active_panel, app.inactive_panel):
            for name, (normal, _selected) in EXPECTED.items():
                assert _name_style(panel, name) == HIGHLIGHT_STYLES[normal], name
            assert _name_style(panel, PLAIN) == ""

        # Select everything with the keyboard: Gray + with the default "*".
        await pilot.press("plus")
        await pilot.pause()
        assert isinstance(app.screen, InputDialog)
        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("tab")
        await pilot.press("plus")
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()

        for panel in (app.active_panel, app.inactive_panel):
            for name, (_normal, selected) in EXPECTED.items():
                assert _name_style(panel, name) == HIGHLIGHT_STYLES[selected], name
            assert _name_style(panel, PLAIN) == SELECTED_FG


@pytest.mark.asyncio
async def test_broken_user_rule_file_falls_back_with_a_notice(tmp_path, monkeypatch):
    bad = tmp_path / "user-highlight.toml"
    bad.write_text("[[rule]\nthis is not toml")
    monkeypatch.setattr("mycom.panels.highlight.USER_HIGHLIGHT_FILE", bad)
    root = tmp_path / "fixture"
    root.mkdir()
    (root / "src").mkdir()

    app = MyComApp()
    async with app.run_test() as pilot:
        app.active_panel.navigate_to(root)
        await pilot.pause()
        assert _name_style(app.active_panel, "src") == HIGHLIGHT_STYLES["hl-dir"]
        notices = [n.message for n in app._notifications]
        assert any("user-highlight.toml" in m and "default highlighting" in m for m in notices)


@pytest.mark.asyncio
async def test_user_rule_file_replaces_shipped_rules(tmp_path, monkeypatch):
    user = tmp_path / "user-highlight.toml"
    user.write_text(
        '[[rule]]\nname = "Markdown"\nmasks = "*.md"\n'
        'normal = "hl-archive"\nselected = "hl-archive-selected"\n'
    )
    monkeypatch.setattr("mycom.panels.highlight.USER_HIGHLIGHT_FILE", user)
    root = tmp_path / "fixture"
    root.mkdir()
    (root / "src").mkdir()
    (root / "a.md").write_text("x")

    app = MyComApp()
    async with app.run_test() as pilot:
        app.active_panel.navigate_to(root)
        await pilot.pause()
        assert _name_style(app.active_panel, "a.md") == HIGHLIGHT_STYLES["hl-archive"]
        assert _name_style(app.active_panel, "src") == ""  # the shipped dir rule is gone


@pytest.mark.asyncio
async def test_same_mask_selects_what_it_highlights(tmp_path, monkeypatch):
    """Cross-feature (F1.20): one mask string, one engine — the selection
    dialog selects exactly the entries a rule with that mask colours."""
    mask = "*.py;*.md|test_*"
    user = tmp_path / "user-highlight.toml"
    user.write_text(
        f'[[rule]]\nname = "Mask"\nmasks = "{mask}"\n'
        'normal = "hl-exec"\nselected = "hl-exec-selected"\n'
    )
    monkeypatch.setattr("mycom.panels.highlight.USER_HIGHLIGHT_FILE", user)
    root = tmp_path / "fixture"
    root.mkdir()
    for name in ("app.py", "test_app.py", "README.MD", "notes.txt", "test_notes.md", "Ü.PY"):
        (root / name).write_text("x")

    app = MyComApp()
    async with app.run_test() as pilot:
        panel = app.active_panel
        panel.navigate_to(root)
        await pilot.pause()
        exec_style = HIGHLIGHT_STYLES["hl-exec"]
        highlighted = {e.name for e in panel._entries if _name_style(panel, e.name) == exec_style}

        await pilot.press("plus")
        await pilot.pause()
        app.screen.query_one("#input").value = mask
        await pilot.press("enter")
        await pilot.pause()

        assert panel.selected_names == highlighted == {"app.py", "README.MD", "Ü.PY"}
