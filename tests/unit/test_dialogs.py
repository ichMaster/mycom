"""Tests for dialog widgets."""

import pytest
from textual.app import ComposeResult
from textual.widgets import Static

from mycom.widgets.dialog import ConfirmDialog, DialogKit, ErrorDialog, InputDialog, ProgressDialog
from tests.support import ThemedApp


class DialogTestApp(ThemedApp):
    def compose(self) -> ComposeResult:
        yield Static("Dialog test host")


@pytest.mark.asyncio
async def test_confirm_dialog_yes():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = None

        def on_dismiss(value: bool) -> None:
            nonlocal result
            result = value

        app.push_screen(ConfirmDialog("Delete file?"), callback=on_dismiss)
        await pilot.pause()
        await pilot.click("#yes")
        await pilot.pause()
        assert result is True


@pytest.mark.asyncio
async def test_confirm_dialog_no():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = None

        def on_dismiss(value: bool) -> None:
            nonlocal result
            result = value

        app.push_screen(ConfirmDialog("Delete file?"), callback=on_dismiss)
        await pilot.pause()
        await pilot.click("#no")
        await pilot.pause()
        assert result is False


@pytest.mark.asyncio
async def test_confirm_dialog_escape():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = None

        def on_dismiss(value: bool) -> None:
            nonlocal result
            result = value

        app.push_screen(ConfirmDialog("Delete file?"), callback=on_dismiss)
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        assert result is False


@pytest.mark.asyncio
async def test_input_dialog_cancel():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = "not_set"

        def on_dismiss(value: str | None) -> None:
            nonlocal result
            result = value

        app.push_screen(InputDialog("Enter name:"), callback=on_dismiss)
        await pilot.pause()
        await pilot.click("#cancel")
        await pilot.pause()
        assert result is None


@pytest.mark.asyncio
async def test_input_dialog_escape():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = "not_set"

        def on_dismiss(value: str | None) -> None:
            nonlocal result
            result = value

        app.push_screen(InputDialog("Enter name:"), callback=on_dismiss)
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        assert result is None


def test_all_four_dialogs_are_dialog_kit_subclasses():
    assert issubclass(ConfirmDialog, DialogKit)
    assert issubclass(InputDialog, DialogKit)
    assert issubclass(ErrorDialog, DialogKit)
    assert issubclass(ProgressDialog, DialogKit)


def test_no_dialog_defines_its_own_default_css():
    """Audit: zero ad-hoc modal code remains outside DialogKit itself."""
    for cls in (ConfirmDialog, InputDialog, ErrorDialog, ProgressDialog):
        assert "DEFAULT_CSS" not in cls.__dict__


@pytest.mark.asyncio
async def test_confirm_dialog_bare_hotkeys():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = None

        def on_dismiss(value: bool) -> None:
            nonlocal result
            result = value

        app.push_screen(ConfirmDialog("Delete file?"), callback=on_dismiss)
        await pilot.pause()
        await pilot.press("n")
        await pilot.pause()
        assert result is False


@pytest.mark.asyncio
async def test_confirm_dialog_alt_hotkey():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = None

        def on_dismiss(value: bool) -> None:
            nonlocal result
            result = value

        app.push_screen(ConfirmDialog("Delete file?"), callback=on_dismiss)
        await pilot.pause()
        await pilot.press("alt+y")
        await pilot.pause()
        assert result is True


@pytest.mark.asyncio
async def test_progress_dialog_escape_does_not_dismiss():
    """Textual dispatches on_key to every MRO class that defines it, so the
    v0.2 `key_escape` no-op didn't actually suppress DialogKit's own escape
    handling — Esc silently dismissed the dialog anyway (code review v0.4).
    The fix routes through the `_on_escape` hook instead."""
    app = DialogTestApp()
    async with app.run_test() as pilot:
        dismissed = False

        def on_dismiss(_value: None) -> None:
            nonlocal dismissed
            dismissed = True

        app.push_screen(ProgressDialog("Working..."), callback=on_dismiss)
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        assert dismissed is False
        assert len(app.screen_stack) == 2


@pytest.mark.asyncio
async def test_input_dialog_select_stem_preselects_name_without_extension():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        app.push_screen(InputDialog("Rename to:", default="report.txt", select_stem=True))
        await pilot.pause()
        input_widget = app.screen.query_one("#input")
        assert input_widget.selected_text == "report"


@pytest.mark.asyncio
async def test_input_dialog_select_stem_selects_whole_name_for_dotfile():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        app.push_screen(InputDialog("Rename to:", default=".gitignore", select_stem=True))
        await pilot.pause()
        input_widget = app.screen.query_one("#input")
        assert input_widget.selected_text == ".gitignore"


@pytest.mark.asyncio
async def test_input_dialog_select_stem_typing_overwrites_selection():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = "not_set"

        def on_dismiss(value: str | None) -> None:
            nonlocal result
            result = value

        app.push_screen(
            InputDialog("Rename to:", default="report.txt", select_stem=True),
            callback=on_dismiss,
        )
        await pilot.pause()
        await pilot.press("x")
        await pilot.press("enter")
        await pilot.pause()
        assert result == "x.txt"


@pytest.mark.asyncio
async def test_input_dialog_enter_submits_value():
    """The v0.1 ad-hoc InputDialog had no Enter handler at all — Enter while
    typing did nothing. Building on DialogKit closes that gap."""
    app = DialogTestApp()
    async with app.run_test() as pilot:
        result = "not_set"

        def on_dismiss(value: str | None) -> None:
            nonlocal result
            result = value

        app.push_screen(InputDialog("Enter name:"), callback=on_dismiss)
        await pilot.pause()
        app.screen.query_one("#input").focus()
        await pilot.pause()
        await pilot.press("f", "o", "o")
        await pilot.press("enter")
        await pilot.pause()
        assert result == "foo"



# --- MC-042: InputDialog's validator hook (contract) ---------------------------


@pytest.mark.asyncio
async def test_input_dialog_validator_keeps_dialog_open_on_error():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        results: list[str | None] = []
        dialog = InputDialog(
            "Value:", default="bad", validator=lambda v: "must be good" if v != "good" else None
        )
        app.push_screen(dialog, callback=results.append)
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        assert app.screen is dialog
        assert dialog.error_text == "must be good"
        assert results == []

        dialog.query_one("#input").value = "good"
        await pilot.pause()
        assert dialog.error_text == ""
        await pilot.press("enter")
        await pilot.pause()
        assert results == ["good"]


@pytest.mark.asyncio
async def test_input_dialog_validator_is_not_consulted_on_cancel():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        calls: list[str] = []
        results: list[str | None] = []

        def validator(value: str) -> str | None:
            calls.append(value)
            return "never valid"

        app.push_screen(InputDialog("Value:", validator=validator), callback=results.append)
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        assert results == [None]
        assert calls == []


@pytest.mark.asyncio
async def test_input_dialog_without_validator_dismisses_with_text():
    app = DialogTestApp()
    async with app.run_test() as pilot:
        results: list[str | None] = []
        dialog = InputDialog("Value:", default="*.[py")
        app.push_screen(dialog, callback=results.append)
        await pilot.pause()
        assert dialog.error_text == ""
        await pilot.press("enter")
        await pilot.pause()
        assert results == ["*.[py"]
