"""MyCom — A modern dual-panel TUI file manager."""

from __future__ import annotations

import contextlib
import logging
import os
import shlex
import subprocess
from pathlib import Path

from textual.app import App, ComposeResult, SuspendNotSupported
from textual.containers import Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Static

from mycom.config import GeneralConfig, load_config
from mycom.console.cd import parse_cd
from mycom.console.pty_runner import run_in_pty
from mycom.console.ring_buffer import RingBuffer
from mycom.editor.detect import NotEditableError, read_text
from mycom.editor.screen import EditorScreen
from mycom.fileops import (
    CancelToken,
    ConflictTypeMismatchError,
    ExecutionResult,
    OpPlan,
    OpProgress,
    PlanEntry,
    build_delete_plan,
    build_plan,
    execute_delete_plan,
    execute_move_plan,
    execute_plan,
    is_readonly,
    path_contains,
    same_filesystem,
)
from mycom.keymap import Keymap
from mycom.logging_setup import configure_logging
from mycom.panels.file_browser import FileBrowserPanel
from mycom.panels.highlight import load_rules
from mycom.panels.views import ViewMode
from mycom.state import PanelState, StateDB
from mycom.theme import FAR_CLASSIC_THEME
from mycom.utils.masks import compile_masks, mask_error_text
from mycom.viewer.screen import ViewerScreen
from mycom.widgets.command_line import CommandLine
from mycom.widgets.conflict_dialog import ConflictDialogPolicy
from mycom.widgets.dialog import ConfirmDialog, ErrorDialog, InputDialog, OperationProgressDialog
from mycom.widgets.header import AppHeader
from mycom.widgets.status_bar import StatusBar

logger = logging.getLogger(__name__)

# Actions that must intercept a key before Textual's own widget-level bindings
# see it (DataTable claims "enter" for select_cursor; Tab is the framework's
# default focus-cycling key) — handled in on_key, not App.bind.
_INTERCEPTED_ACTIONS = frozenset({"switch_panel", "open", "go_up", "quick_search"})

_RESIZE_STEPS = (30, 50, 70)

# Below this many files, a delete's own progress dialog would just flicker —
# only a genuinely large tree gets one.
_DELETE_PROGRESS_THRESHOLD_FILES = 20

_SAVE_DEBOUNCE_SECONDS = 0.5


def _resolve_startup_path(path: Path) -> Path:
    """A saved/configured path that no longer exists (or isn't a directory)
    falls back to the nearest existing ancestor, then $HOME.

    The filesystem root always exists, so a naive "walk up until is_dir()"
    would silently return "/" for a fully-vanished path instead of ever
    reaching the documented $HOME fallback — treat reaching the root without
    finding a real ancestor as exhausting the search.
    """
    candidate = path
    while candidate != candidate.parent and not candidate.is_dir():
        candidate = candidate.parent
    if candidate == candidate.parent:  # walked all the way to "/"
        return Path.home()
    return candidate


class _MessageScreen(ModalScreen[None]):
    """A bespoke, minimal blocking screen for the "Press any key" / exit-
    code restore step after a console command runs. Not a DialogKit dialog
    — there's no title/message/button-row shape to reuse, just "show text,
    wait for one key" — so a small purpose-built screen is the honest fit."""

    DEFAULT_CSS = """
    _MessageScreen {
        align: center middle;
    }
    _MessageScreen > Static {
        background: $dialog-bg;
        color: $dialog-fg;
        border: thick $dialog-fg;
        padding: 1 2;
    }
    """

    def __init__(self, message: str) -> None:
        super().__init__()
        self._message = message

    def compose(self) -> ComposeResult:
        yield Static(self._message)

    def on_key(self, event) -> None:
        event.stop()
        self.dismiss(None)


class _ConsoleOutputScreen(ModalScreen[None]):
    """Ctrl+O: the last command's output (F0.11), scrollable — unlike
    `_MessageScreen`'s always-short text, this can be up to 100k lines.
    Any key (or Esc) dismisses, returning to the panels unchanged; nothing
    re-runs."""

    DEFAULT_CSS = """
    _ConsoleOutputScreen {
        background: $panel-bg;
    }
    _ConsoleOutputScreen > VerticalScroll {
        width: 1fr;
        height: 1fr;
    }
    _ConsoleOutputScreen Static {
        width: auto;
        color: $panel-fg;
    }
    """

    def __init__(self, text: str) -> None:
        super().__init__()
        self._text = text or "No output yet"

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            yield Static(self._text)

    def on_key(self, event) -> None:
        event.stop()
        self.dismiss(None)


class MyComApp(App):
    """MyCom dual-panel file manager application."""

    TITLE = "MyCom"
    CSS_PATH = "app.tcss"

    def on_key(self, event) -> None:
        if len(self.screen_stack) > 1:
            # A modal (dialog) is on top — panel-key interception must not
            # leak through to the panel underneath (e.g. Enter dismissing a
            # dialog must not also navigate/go-up the panel behind it).
            return
        panel = self.active_panel
        if panel.quick_search_active:
            if self._handle_quick_search_key(event):
                return
            # Any other key (Esc aside) ends the search and then does its own job.
            panel.end_quick_search()
        if self._command_line.input.has_focus:
            if (
                "quick_search" in self._keymap.actions_for_key(event.key, context="panel")
                and not self._command_line.input.value
            ):
                # FAR: Alt+<letter> searches the panel even from an empty command line.
                event.prevent_default()
                event.stop()
                panel.file_list.focus()
                panel.start_quick_search(event.key.rsplit("+", 1)[-1])
                return
            # Every key while typing a command belongs to the Input itself
            # (editing, Enter-submits via on_input_submitted, Escape via
            # key_escape) — control keys like Backspace bubble up to here
            # same as any other key, and must never also drive panel
            # navigation underneath while the user is just editing text.
            return
        actions = self._keymap.actions_for_key(event.key, context="panel")
        if "quick_search" in actions:
            event.prevent_default()
            event.stop()
            panel.start_quick_search(event.key.rsplit("+", 1)[-1])
        elif "switch_panel" in actions:
            event.prevent_default()
            event.stop()
            self.action_switch_panel()
        elif "open" in actions:
            self._handle_enter()
        elif "go_up" in actions:
            self.active_panel.navigate_up()
            self._command_line.set_cwd(self.active_panel.current_path)
            self._schedule_save()
        elif not actions and event.is_printable and event.character:
            # No keymap action claims this key — FAR behavior: printable
            # typing always goes to the command line, never the panel.
            event.prevent_default()
            event.stop()
            self._command_line.focus_input()
            self._command_line.input.insert_text_at_cursor(event.character)

    def _handle_quick_search_key(self, event) -> bool:
        """Route one key while the active panel's quick search is on (F1.1).

        Returns True if the search consumed the key; False means the key ends
        the search and goes on to its normal handling (navigation keys, Tab,
        Enter, F-keys, ...).
        """
        panel = self.active_panel
        actions = self._keymap.actions_for_key(event.key, context="quick_search")
        if "quick_search_next" in actions:
            panel.quick_search_next()
        elif "quick_search_back" in actions:
            panel.shorten_quick_search()
        elif "quick_search_end" in actions:
            panel.end_quick_search()
        elif "quick_search" in self._keymap.actions_for_key(event.key, context="panel"):
            panel.extend_quick_search(event.key.rsplit("+", 1)[-1])
        elif event.is_printable and event.character:
            panel.extend_quick_search(event.character)
        else:
            return False
        event.prevent_default()
        event.stop()
        return True

    def _handle_enter(self) -> None:
        panel = self.active_panel
        name = panel.file_list.selected_name
        if name is None:
            return
        if name == "..":
            panel.navigate_up()
            self._command_line.set_cwd(panel.current_path)
            return
        target = panel.current_path / name
        if target.is_dir():
            try:
                panel.navigate_to(target)
                self._command_line.set_cwd(panel.current_path)
                self._schedule_save()
            except PermissionError:
                self.notify("Permission denied", severity="error")
        # File open is handled by viewer/editor in later phases

    def __init__(self) -> None:
        super().__init__()
        self.register_theme(FAR_CLASSIC_THEME)
        self.theme = "far-classic"
        configure_logging()
        self._config = load_config()
        self._keymap = Keymap(self._config.keybindings)
        # Loaded once, shared by both panels (F1.2); a bad user file falls
        # back to the shipped rules and carries a notice shown on mount.
        self._highlight_rules = load_rules()
        try:
            self._state_db: StateDB | None = StateDB()
        except Exception:
            logger.warning("Could not open state DB — persistence disabled", exc_info=True)
            self._state_db = None
        self._save_timer = None
        for key, action, label in self._keymap.bindings_for_context("panel"):
            if action in _INTERCEPTED_ACTIONS:
                continue
            self.bind(key, action, description=label)
        self._left_panel: FileBrowserPanel | None = None
        self._right_panel: FileBrowserPanel | None = None
        self._command_line: CommandLine | None = None
        self._console_buffer = RingBuffer()
        self._active_side: str = "left"
        self._resize_index: int = _RESIZE_STEPS.index(50)
        self._show_hidden: bool = False  # re-derived from config/state in compose()
        self._pending_view_modes: dict[str, ViewMode] = {}

    def _app_state(self, key: str, default: str | None = None) -> str | None:
        if self._state_db is None:
            return default
        return self._state_db.get_app_state(key, default=default)

    def compose(self) -> ComposeResult:
        general = self._config.general

        saved_hidden = self._app_state("show_hidden")
        self._show_hidden = (
            saved_hidden == "true" if saved_hidden is not None else general.show_hidden
        )

        saved_active_side = self._app_state("active_side")
        if saved_active_side in ("left", "right"):
            self._active_side = saved_active_side

        saved_resize = self._app_state("resize_index")
        if saved_resize is not None and saved_resize.isdigit():
            index = int(saved_resize)
            if 0 <= index < len(_RESIZE_STEPS):
                self._resize_index = index

        yield AppHeader()
        with Horizontal(id="panel-container"):
            self._left_panel = self._build_panel("left", "left-panel", general)
            self._right_panel = self._build_panel("right", "right-panel", general)
            yield self._left_panel
            yield self._right_panel
        self._command_line = CommandLine(cwd=self.active_panel.current_path)
        yield self._command_line
        yield StatusBar(keymap=self._keymap, scope="panel")

    def on_command_line_submitted(self, event: CommandLine.Submitted) -> None:
        target = parse_cd(event.text)
        if target is not None:
            target_path = Path(target)
            if not target_path.is_absolute():
                # Relative paths resolve against the active panel's shown
                # directory — cd-sync's whole point is that this app never
                # relies on the process's own (untouched) OS-level cwd.
                target_path = self.active_panel.current_path / target_path
            # navigate_to() shows its own error dialog and keeps the
            # previous path on failure — it never raises.
            self.active_panel.navigate_to(target_path)
            self._command_line.set_cwd(self.active_panel.current_path)
            # Submitting leaves the Input focused (nothing about a message
            # post changes focus) — return it to the panel so the next
            # keypress (Tab, arrows, F-keys, ...) reaches panel navigation
            # immediately, instead of being silently swallowed by on_key's
            # has-focus guard. The non-cd branch does this itself, in
            # _finish_command, once the run actually completes.
            self.active_panel.file_list.focus()
        else:
            self._run_command(event.text)

    def _run_command(self, text: str) -> None:
        """Hand the real terminal to `text` through a PTY (F0.11): the child
        gets full interactivity (vim, htop, git rebase -i all work because
        the terminal really is theirs) while output is teed into the
        console ring buffer for Ctrl+O recall (MC-035).

        `App.suspend()` is a synchronous, blocking call — while suspended,
        Textual isn't processing any messages anyway (the terminal really
        has been handed to the child), so blocking this handler for the
        command's whole duration is correct, not a single-writer violation.
        What must NOT happen is `await`-ing a screen's dismissal here
        afterward: Textual runs one message handler to full completion
        before dispatching the next, so a handler that awaits a Future only
        a *later* keypress's message can resolve deadlocks the very message
        loop that keypress needs to reach — the callback form (matching
        every other multi-step dialog flow in this app) defers the
        continuation to a new, separate message dispatch instead.
        """
        cwd = self.active_panel.current_path
        self._console_buffer.clear()
        try:
            with self.suspend():
                exit_code = run_in_pty(text, cwd, self._console_buffer.append)
        except (OSError, SuspendNotSupported) as exc:
            self.push_screen(
                _MessageScreen(f"Command failed: {exc}\n\nPress any key"),
                callback=self._finish_command,
            )
            return
        if self._console_buffer.had_output or exit_code != 0:
            lines = [] if exit_code == 0 else [f"Exit code: {exit_code}"]
            lines.append("Press any key")
            self.push_screen(_MessageScreen("\n".join(lines)), callback=self._finish_command)
            return
        self._finish_command(None)

    def _finish_command(self, _result: None) -> None:
        self.active_panel.refresh_listing()
        self.inactive_panel.refresh_listing()
        self.active_panel.file_list.focus()

    def _build_panel(self, side: str, widget_id: str, general: GeneralConfig) -> FileBrowserPanel:
        saved: PanelState | None = self._state_db.get_panel_state(side) if self._state_db else None
        if saved is not None:
            start_path = _resolve_startup_path(Path(saved.path))
            sort_field = saved.sort_field
            sort_ascending = saved.sort_ascending
            with contextlib.suppress(ValueError):
                self._pending_view_modes[widget_id] = ViewMode(saved.view_mode)
        else:
            start_path = Path.cwd()
            sort_field = general.default_sort
            sort_ascending = general.default_sort_direction == "asc"
        return FileBrowserPanel(
            start_path=start_path,
            id=widget_id,
            show_hidden=self._show_hidden,
            sort_field=sort_field,
            sort_ascending=sort_ascending,
            highlight_rules=self._highlight_rules,
        )

    def on_mount(self) -> None:
        self.active_panel.activate()
        if self._highlight_rules.notice:
            self.notify(self._highlight_rules.notice, severity="warning", timeout=8)
        for panel in (self._left_panel, self._right_panel):
            mode = self._pending_view_modes.get(panel.id or "")
            if mode is not None:
                panel.set_view_mode(mode)
        self._pending_view_modes.clear()
        self._apply_panel_widths()

    @property
    def active_panel(self) -> FileBrowserPanel:
        if self._active_side == "left":
            return self._left_panel  # type: ignore[return-value]
        return self._right_panel  # type: ignore[return-value]

    @property
    def inactive_panel(self) -> FileBrowserPanel:
        if self._active_side == "left":
            return self._right_panel  # type: ignore[return-value]
        return self._left_panel  # type: ignore[return-value]

    def action_switch_panel(self) -> None:
        self.active_panel.deactivate()
        self._active_side = "right" if self._active_side == "left" else "left"
        self.active_panel.activate()
        self.active_panel.file_list.focus()
        self._command_line.set_cwd(self.active_panel.current_path)
        self._apply_panel_widths()
        self._schedule_save()

    def action_panel_swap(self) -> None:
        """Swap both panels' paths, cursor positions, and selections (Ctrl+U)."""
        left, right = self._left_panel, self._right_panel
        left_path, right_path = left.current_path, right.current_path
        left_cursor = left.file_list.selected_name
        right_cursor = right.file_list.selected_name
        left_selected, right_selected = left.selected_names, right.selected_names
        left.navigate_to(right_path)
        right.navigate_to(left_path)
        left.replace_selection(right_selected)
        right.replace_selection(left_selected)
        if right_cursor is not None:
            left.file_list.select_by_name(right_cursor)
        if left_cursor is not None:
            right.file_list.select_by_name(left_cursor)
        self._command_line.set_cwd(self.active_panel.current_path)
        self._schedule_save()

    def action_view_brief(self) -> None:
        self.active_panel.set_view_mode(ViewMode.BRIEF)
        self._schedule_save()

    def action_view_full(self) -> None:
        self.active_panel.set_view_mode(ViewMode.FULL)
        self._schedule_save()

    def action_view_wide(self) -> None:
        self.active_panel.set_view_mode(ViewMode.WIDE)
        self._schedule_save()

    def action_sort_name(self) -> None:
        self.active_panel.set_sort("name")
        self._schedule_save()

    def action_sort_ext(self) -> None:
        self.active_panel.set_sort("extension")
        self._schedule_save()

    def action_sort_mtime(self) -> None:
        self.active_panel.set_sort("date")
        self._schedule_save()

    def action_sort_size(self) -> None:
        self.active_panel.set_sort("size")
        self._schedule_save()

    def action_select_toggle(self) -> None:
        self.active_panel.toggle_selection_at_cursor()

    def action_select_mask(self) -> None:
        self._open_mask_dialog(select=True)

    def action_deselect_mask(self) -> None:
        self._open_mask_dialog(select=False)

    def action_select_invert(self) -> None:
        self.active_panel.invert_selection()

    def action_toggle_hidden(self) -> None:
        """Ctrl+H: global toggle — both panels update from a single keypress."""
        self._show_hidden = not self._show_hidden
        self._left_panel.set_show_hidden(self._show_hidden)
        self._right_panel.set_show_hidden(self._show_hidden)
        self._schedule_save()

    def action_toggle_console(self) -> None:
        """Ctrl+O: recall the last command's output — a pure view, nothing
        re-runs and no state changes."""
        self.push_screen(_ConsoleOutputScreen(self._console_buffer.text()))

    def _open_mask_dialog(self, *, select: bool) -> None:
        panel = self.active_panel
        verb = "Select" if select else "Deselect"

        def on_dismiss(pattern: str | None) -> None:
            if pattern:
                panel.select_by_mask(compile_masks(pattern), select)

        self.push_screen(
            InputDialog(
                f"{verb} files matching (e.g. *.py;*.md|test_*):",
                default="*",
                validator=mask_error_text,
            ),
            callback=on_dismiss,
        )

    def _cursor_file(self) -> Path | None:
        """The active panel's cursor file, or `None` if the cursor is on a
        directory, "..", or nothing is selected — shared by every F3/F4/
        Alt+F4 handler's notion of "the current file"."""
        panel = self.active_panel
        name = panel.file_list.selected_name
        if name is None or name == "..":
            return None
        target = panel.current_path / name
        if target.is_dir():
            return None
        return target

    def action_view(self) -> None:
        target = self._cursor_file()
        if target is None:
            return
        self._push_viewer(target)

    def _push_viewer(self, path: Path) -> None:
        try:
            screen = ViewerScreen(path, self._keymap)
        except OSError as exc:
            self.push_screen(ErrorDialog(f"Cannot open {path.name}: {exc}"))
            return

        def on_dismiss(result: str | None) -> None:
            if result == "edit":
                # F6 hands off to the editor at the same file, top of file
                # (F0.12's own acceptance box — not the viewer's scroll
                # position).
                self._open_editor(path)

        self.push_screen(screen, callback=on_dismiss)

    def action_edit(self) -> None:
        target = self._cursor_file()
        if target is None:
            return
        if self._config.editor.external_default:
            self._run_external_editor(target)
            return
        self._open_editor(target)

    def _open_editor(self, path: Path) -> None:
        try:
            text, eol, trailing_newline = read_text(path)
        except NotEditableError as exc:
            reason = "binary" if exc.reason == "binary" else "too large to edit"
            self.notify(f'"{path.name}" is {reason} — opening in the viewer instead.')
            self._push_viewer(path)
            return
        except OSError as exc:
            self.push_screen(ErrorDialog(f"Cannot open {path.name}: {exc}"))
            return

        def on_close(_result: None) -> None:
            self.active_panel.refresh_listing()
            self.inactive_panel.refresh_listing()
            self.active_panel.file_list.focus()

        self.push_screen(
            EditorScreen(path, self._keymap, text, eol, trailing_newline),
            callback=on_close,
        )

    def action_edit_external(self) -> None:
        """Alt+F4: the permanent $EDITOR escape hatch (F0.13) — hands the
        whole terminal to the user's real editor via the same suspend/
        resume mechanism v0.5's command execution uses. `editor.
        external_default` makes plain F4 do this too."""
        target = self._cursor_file()
        if target is None:
            return
        self._run_external_editor(target)

    def _run_external_editor(self, path: Path) -> None:
        # $EDITOR conventionally can carry flags (EDITOR="code --wait",
        # "vim -O", ...) — shlex-split it into a real argv rather than
        # treating the whole string as a single binary name (code review
        # #2). `or ["vi"]` covers both "unset" and "set to empty/blank".
        argv = shlex.split(os.environ.get("EDITOR", "")) or ["vi"]
        try:
            with self.suspend():
                subprocess.run([*argv, str(path)])
        except (OSError, SuspendNotSupported) as exc:
            self.push_screen(ErrorDialog(f"Cannot launch external editor: {exc}"))
            return
        self.active_panel.refresh_listing()
        self.inactive_panel.refresh_listing()

    def action_copy(self) -> None:
        panel = self.active_panel
        sources = panel.get_selected_files()
        if not sources:
            return
        label = sources[0].name if len(sources) == 1 else f"{len(sources)} files"
        default_target = self.inactive_panel.current_path

        def on_dismiss(target_text: str | None) -> None:
            if not target_text:
                return
            target_dir = Path(target_text)
            if self._refuses_operation_target(sources, target_dir):
                self.push_screen(
                    ErrorDialog(
                        "Cannot copy: the destination is the source itself, inside it, "
                        "or would overwrite it in place."
                    )
                )
                return
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                self.push_screen(ErrorDialog(f"Cannot create {target_dir}: {exc.strerror or exc}"))
                return
            self._run_copy(panel, sources, target_dir)

        self.push_screen(
            InputDialog(f'Copy "{label}" to:', default=str(default_target)),
            callback=on_dismiss,
        )

    @staticmethod
    def _refuses_operation_target(sources: list[Path], target_dir: Path) -> bool:
        """Refuse a copy/move source into itself, into its own subdirectory,
        or onto itself in place (same dir + same name — would truncate the
        source, see mycom.fileops.engine.copy_entry's same-file guard)."""
        resolved_target = target_dir.resolve()
        for src in sources:
            if path_contains(src, target_dir):
                return True
            if src.parent.resolve() == resolved_target:
                return True
        return False

    def _run_copy(self, panel: FileBrowserPanel, sources: list[Path], target_dir: Path) -> None:
        try:
            plan = build_plan(sources, target_dir)
        except OSError as exc:
            self._show_operation_error(None, f"Cannot copy: {exc}")
            return
        cancel = CancelToken()
        conflict_policy = ConflictDialogPolicy(self, target_dir)
        progress_dialog = OperationProgressDialog(
            cancel, title=f'Copying to "{target_dir}"', total_bytes=plan.total_bytes
        )
        self.push_screen(progress_dialog)

        def on_progress(progress: OpProgress) -> None:
            self.call_from_thread(progress_dialog.update_progress, progress)

        def worker() -> None:
            try:
                execute_plan(plan, cancel, conflict_policy, on_progress)
            except ConflictTypeMismatchError as exc:
                message = self._type_mismatch_message("copy", exc)
                self.call_from_thread(self._show_operation_error, progress_dialog, message)
                return
            except OSError as exc:
                message = f"Copy failed: {exc}"
                self.call_from_thread(self._show_operation_error, progress_dialog, message)
                return
            self.call_from_thread(self._finish_copy, progress_dialog, panel, sources)

        self.run_worker(worker, thread=True)

    def _finish_copy(
        self, progress_dialog: OperationProgressDialog, panel: FileBrowserPanel, sources: list[Path]
    ) -> None:
        progress_dialog.dismiss(None)
        self.inactive_panel.refresh_listing()
        self.active_panel.refresh_listing()
        panel.deselect(src.name for src in sources)

    def _show_operation_error(
        self, progress_dialog: OperationProgressDialog | None, message: str
    ) -> None:
        """Shared failure path for any file-operation worker: dismiss its
        progress dialog (if any), show the error, and refresh both panels —
        used for both ConflictTypeMismatchError and any plain OSError a
        worker (permission denied, disk full, a vanished source, ...) can
        raise. Without this, an uncaught exception in a run_worker(thread=
        True) callable crashes the whole app (Textual's default
        exit_on_error=True) instead of showing a recoverable error."""
        if progress_dialog is not None:
            progress_dialog.dismiss(None)
        self.push_screen(ErrorDialog(message))
        self.inactive_panel.refresh_listing()
        self.active_panel.refresh_listing()

    @staticmethod
    def _type_mismatch_message(verb: str, exc: ConflictTypeMismatchError) -> str:
        return f"Cannot {verb}: a file exists where a folder is expected at {exc.entry.dst}"

    def action_move(self) -> None:
        panel = self.active_panel
        sources = panel.get_selected_files()
        if not sources:
            return
        label = sources[0].name if len(sources) == 1 else f"{len(sources)} files"
        default_target = self.inactive_panel.current_path

        def on_dismiss(target_text: str | None) -> None:
            if not target_text:
                return
            target_dir = Path(target_text)
            if self._refuses_operation_target(sources, target_dir):
                self.push_screen(
                    ErrorDialog(
                        "Cannot move: the destination is the source itself, inside it, "
                        "or would overwrite it in place."
                    )
                )
                return
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                self.push_screen(ErrorDialog(f"Cannot create {target_dir}: {exc.strerror or exc}"))
                return
            self._run_move(panel, sources, target_dir)

        self.push_screen(
            InputDialog(f'Move "{label}" to:', default=str(default_target)),
            callback=on_dismiss,
        )

    def _run_move(self, panel: FileBrowserPanel, sources: list[Path], target_dir: Path) -> None:
        try:
            plan = build_plan(sources, target_dir)
        except OSError as exc:
            self._show_operation_error(None, f"Cannot move: {exc}")
            return
        cancel = CancelToken()
        conflict_policy = ConflictDialogPolicy(self, target_dir)
        # Same-filesystem entries move via instant rename() — no progress
        # dialog flicker for what's effectively a zero-cost operation. Only a
        # genuinely cross-device plan (copy + verified delete) gets one.
        same_fs = all(same_filesystem(entry.src, target_dir) for entry in plan.entries)
        progress_dialog = (
            None
            if same_fs
            else OperationProgressDialog(
                cancel, title=f'Moving to "{target_dir}"', total_bytes=plan.total_bytes
            )
        )
        if progress_dialog is not None:
            self.push_screen(progress_dialog)

        def on_progress(progress: OpProgress) -> None:
            if progress_dialog is not None:
                self.call_from_thread(progress_dialog.update_progress, progress)

        def worker() -> None:
            try:
                execute_move_plan(plan, cancel, conflict_policy, on_progress)
            except ConflictTypeMismatchError as exc:
                message = self._type_mismatch_message("move", exc)
                self.call_from_thread(self._show_operation_error, progress_dialog, message)
                return
            except OSError as exc:
                message = f"Move failed: {exc}"
                self.call_from_thread(self._show_operation_error, progress_dialog, message)
                return
            self.call_from_thread(self._finish_move, progress_dialog, panel, sources)

        self.run_worker(worker, thread=True)

    def _finish_move(
        self,
        progress_dialog: OperationProgressDialog | None,
        panel: FileBrowserPanel,
        sources: list[Path],
    ) -> None:
        if progress_dialog is not None:
            progress_dialog.dismiss(None)
        self.inactive_panel.refresh_listing()
        self.active_panel.refresh_listing()
        panel.deselect(src.name for src in sources)

    def action_mkdir(self) -> None:
        self._prompt_mkdir(self.active_panel, "")

    def _prompt_mkdir(self, panel: FileBrowserPanel, default: str) -> None:
        def on_dismiss(name: str | None) -> None:
            if not name:
                return
            target = panel.current_path / name
            try:
                target.mkdir(parents=True)
            except FileExistsError:
                # Re-open the same prompt, pre-filled, once the error is
                # dismissed — a retry loop, not a dead end.
                self.push_screen(
                    ErrorDialog(f'"{name}" already exists.'),
                    callback=lambda _: self._prompt_mkdir(panel, name),
                )
                return
            except (OSError, ValueError) as exc:
                self.push_screen(ErrorDialog(f"Cannot create {target}: {exc}"))
                return
            panel.refresh_listing()
            panel.file_list.select_by_name(name.split("/")[0])

        self.push_screen(
            InputDialog("Create directory:", default=default),
            callback=on_dismiss,
        )

    def action_delete(self) -> None:
        panel = self.active_panel
        sources = panel.get_selected_files()
        if not sources:
            return
        label = sources[0].name if len(sources) == 1 else f"{len(sources)} files"
        prompt = f'Delete "{label}"?' if len(sources) == 1 else f"Delete {len(sources)} files?"
        # Peek at "next survivor" without committing to the cursor move yet —
        # a cancelled delete must leave the cursor exactly where it was.
        # Skip past any row that's itself being deleted (e.g. a multi-select
        # of adjacent rows), so the cursor doesn't land on a name that's
        # about to vanish too.
        source_names = {src.name for src in sources}
        original_name = panel.file_list.selected_name
        next_name = None
        seen: set[str] = set()
        while True:
            panel.file_list.action_cursor_down()
            candidate = panel.file_list.selected_name
            if candidate is None or candidate in seen:
                break
            seen.add(candidate)
            if candidate not in source_names:
                next_name = candidate
                break
        if original_name:
            panel.file_list.select_by_name(original_name)

        non_empty_dirs = [
            src for src in sources if src.is_dir() and not src.is_symlink() and any(src.iterdir())
        ]

        if not self._config.general.confirm_delete:
            # Only the routine confirmation is skippable — the stronger
            # non-empty-directory and read-only-file prompts are safety
            # warnings, not routine confirmations, and always still show.
            self._confirm_next_nonempty_dir(panel, sources, non_empty_dirs, next_name)
            return

        def on_confirm(confirmed: bool) -> None:
            if confirmed:
                self._confirm_next_nonempty_dir(panel, sources, non_empty_dirs, next_name)

        self.push_screen(ConfirmDialog(prompt), callback=on_confirm)

    def _confirm_next_nonempty_dir(
        self,
        panel: FileBrowserPanel,
        sources: list[Path],
        remaining_dirs: list[Path],
        next_name: str | None,
    ) -> None:
        if not remaining_dirs:
            try:
                plan = build_delete_plan(sources)
            except OSError as exc:
                self._show_operation_error(None, f"Cannot delete: {exc}")
                return
            readonly = [e for e in plan.entries if not e.is_dir and is_readonly(e.src)]
            self._confirm_next_readonly(panel, plan, readonly, set(), next_name)
            return
        dir_path = remaining_dirs[0]

        def on_confirm(confirmed: bool) -> None:
            if not confirmed:
                return
            self._confirm_next_nonempty_dir(panel, sources, remaining_dirs[1:], next_name)

        self.push_screen(
            ConfirmDialog(f'Directory "{dir_path.name}" is not empty. Delete anyway?'),
            callback=on_confirm,
        )

    def _confirm_next_readonly(
        self,
        panel: FileBrowserPanel,
        plan: OpPlan,
        remaining_readonly: list[PlanEntry],
        excluded: set[Path],
        next_name: str | None,
    ) -> None:
        if not remaining_readonly:
            entries = tuple(e for e in plan.entries if e.src not in excluded)
            final_plan = OpPlan(
                entries,
                sum(e.size for e in entries if not e.is_dir),
                sum(1 for e in entries if not e.is_dir),
            )
            self._run_delete(panel, final_plan, next_name)
            return
        entry = remaining_readonly[0]

        def on_confirm(confirmed: bool) -> None:
            next_excluded = excluded if confirmed else excluded | {entry.src}
            self._confirm_next_readonly(
                panel, plan, remaining_readonly[1:], next_excluded, next_name
            )

        self.push_screen(
            ConfirmDialog(f'Delete read-only file "{entry.src.name}"?'),
            callback=on_confirm,
        )

    def _run_delete(self, panel: FileBrowserPanel, plan: OpPlan, next_name: str | None) -> None:
        if not plan.entries:
            return
        cancel = CancelToken()
        show_progress = plan.total_files >= _DELETE_PROGRESS_THRESHOLD_FILES
        progress_dialog = (
            OperationProgressDialog(cancel, title="Deleting…", total_bytes=plan.total_bytes)
            if show_progress
            else None
        )
        if progress_dialog is not None:
            self.push_screen(progress_dialog)

        def on_progress(progress: OpProgress) -> None:
            if progress_dialog is not None:
                self.call_from_thread(progress_dialog.update_progress, progress)

        def worker() -> None:
            try:
                execute_delete_plan(plan, cancel, on_progress)
            except OSError as exc:
                message = f"Delete failed: {exc}"
                self.call_from_thread(self._show_operation_error, progress_dialog, message)
                return
            self.call_from_thread(self._finish_delete, progress_dialog, panel, next_name)

        self.run_worker(worker, thread=True)

    def _finish_delete(
        self,
        progress_dialog: OperationProgressDialog | None,
        panel: FileBrowserPanel,
        next_name: str | None,
    ) -> None:
        if progress_dialog is not None:
            progress_dialog.dismiss(None)
        panel.refresh_listing()
        if next_name:
            panel.file_list.select_by_name(next_name)

    def action_rename(self) -> None:
        panel = self.active_panel
        name = panel.file_list.selected_name
        if name is None or name == "..":
            return
        src = panel.current_path / name

        def on_dismiss(new_name: str | None) -> None:
            if not new_name or new_name == name:
                return
            self._run_rename(panel, src, new_name)

        self.push_screen(
            InputDialog(f'Rename "{name}" to:', default=name, select_stem=True),
            callback=on_dismiss,
        )

    def _run_rename(self, panel: FileBrowserPanel, src: Path, new_name: str) -> None:
        target = panel.current_path / new_name
        try:
            is_dir = src.is_dir() and not src.is_symlink()
            is_symlink = src.is_symlink()
            size = 0 if is_dir or is_symlink else src.stat().st_size
        except OSError as exc:
            self._show_operation_error(None, f"Cannot rename: {exc}")
            return
        entry = PlanEntry(src=src, dst=target, is_dir=is_dir, is_symlink=is_symlink, size=size)
        plan = OpPlan((entry,), size, 0 if is_dir else 1)
        cancel = CancelToken()
        # Always same-directory, so always same-filesystem — move_entry takes
        # the instant rename() path; a conflict still goes through the same
        # ConflictDialog copy/move use.
        conflict_policy = ConflictDialogPolicy(self, panel.current_path)

        def worker() -> None:
            try:
                result = execute_move_plan(plan, cancel, conflict_policy, lambda p: None)
            except ConflictTypeMismatchError as exc:
                message = self._type_mismatch_message("rename", exc)
                self.call_from_thread(self._show_operation_error, None, message)
                return
            except OSError as exc:
                message = f"Rename failed: {exc}"
                self.call_from_thread(self._show_operation_error, None, message)
                return
            self.call_from_thread(self._finish_rename, panel, result)

        self.run_worker(worker, thread=True)

    def _finish_rename(self, panel: FileBrowserPanel, result: ExecutionResult) -> None:
        panel.refresh_listing()
        if result.completed:
            panel.file_list.select_by_name(result.completed[-1].dst.name)

    def action_resize_grow(self) -> None:
        self._resize_index = min(self._resize_index + 1, len(_RESIZE_STEPS) - 1)
        self._apply_panel_widths()
        self._schedule_save()

    def action_resize_shrink(self) -> None:
        self._resize_index = max(self._resize_index - 1, 0)
        self._apply_panel_widths()
        self._schedule_save()

    def _apply_panel_widths(self) -> None:
        pct = _RESIZE_STEPS[self._resize_index]
        self.active_panel.styles.width = f"{pct}%"
        self.inactive_panel.styles.width = "1fr"

    def _schedule_save(self) -> None:
        if self._state_db is None:
            return
        if self._save_timer is not None:
            self._save_timer.stop()
        self._save_timer = self.set_timer(_SAVE_DEBOUNCE_SECONDS, self._flush_state)

    def _flush_state(self) -> None:
        if self._state_db is None:
            return
        self._save_timer = None
        try:
            for side, panel in (("left", self._left_panel), ("right", self._right_panel)):
                if panel is None:
                    continue
                self._state_db.save_panel_state(
                    side,
                    str(panel.current_path),
                    panel.sort_field,
                    panel.sort_ascending,
                    panel.view_mode.value,
                )
            self._state_db.save_app_state("show_hidden", "true" if self._show_hidden else "false")
            self._state_db.save_app_state("active_side", self._active_side)
            self._state_db.save_app_state("resize_index", str(self._resize_index))
        except Exception:
            # A save failure (locked DB, full disk, read-only FS, ...) must
            # never block quitting or crash into the panic screen — same
            # graceful-degradation posture as __init__'s StateDB() try/except.
            logger.warning("Failed to save state — continuing without it", exc_info=True)

    async def action_quit(self) -> None:
        if self._save_timer is not None:
            self._save_timer.stop()
            self._save_timer = None
        self._flush_state()
        await super().action_quit()


def main():
    app = MyComApp()
    app.run()


if __name__ == "__main__":
    main()
