"""File browser panel composing PathBar and FileList."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from pathlib import Path

from textual.app import ComposeResult
from textual.widgets import Static

from mycom.operations.sort import SORT_FIELDS, sort_entries
from mycom.panels.base import BasePanel, PanelMode
from mycom.panels.footer import DiskSpace, disk_space, format_footer, listing_totals
from mycom.panels.highlight import RuleSet
from mycom.panels.quick_search import find_matches, landing, next_match
from mycom.panels.views import ViewMode
from mycom.utils.fs import FileEntry, format_date, format_permissions, format_size, list_directory
from mycom.utils.masks import MaskSet, compile_masks
from mycom.widgets.dialog import ErrorDialog
from mycom.widgets.file_list import FileList
from mycom.widgets.path_bar import PathBar

logger = logging.getLogger(__name__)


class FileBrowserPanel(BasePanel):
    """Dual-panel file browser combining a path bar and file list."""

    DEFAULT_CSS = """
    FileBrowserPanel {
        height: 1fr;
        border: solid $panel-border;
        layout: vertical;
        background: $panel-bg;
    }
    FileBrowserPanel.active {
        border: solid $panel-border;
    }
    FileBrowserPanel > .footer {
        height: 1;
        background: $panel-bg;
        color: $panel-fg;
    }
    FileBrowserPanel > .quick-search {
        position: absolute;
        width: auto;
        min-width: 16;
        height: 1;
        padding: 0 1;
        background: $qs-bg;
        color: $qs-fg;
        display: none;
    }
    FileBrowserPanel > .quick-search.no-match {
        background: $qs-nomatch-bg;
        color: $qs-nomatch-fg;
    }
    """

    def __init__(
        self,
        start_path: Path | None = None,
        show_hidden: bool = False,
        sort_field: str = "name",
        sort_ascending: bool = True,
        highlight_rules: RuleSet | None = None,
        **kwargs,
    ) -> None:
        super().__init__(mode=PanelMode.FILE_BROWSER, **kwargs)
        self._highlight_rules = highlight_rules
        self._current_path = start_path or Path.cwd()
        self._path_bar = PathBar(path=self._current_path)
        self._file_list = FileList()
        self._footer = Static("", classes="footer", markup=False)
        self._disk: DiskSpace | None = None
        # Quick search (F1.1): drawn over the panel's last row, no layout shift.
        self._quick_search = Static("", classes="quick-search", markup=False)
        self._qs_pattern: str | None = None  # None = not searching
        self._qs_matches: list[int] = []
        self._show_hidden = show_hidden
        self._entries: list[FileEntry] = []
        if sort_field not in SORT_FIELDS:
            logger.warning(
                "Unrecognized default_sort %r, falling back to 'name'", sort_field
            )
            sort_field = "name"
        self._sort_field = sort_field
        self._sort_ascending = sort_ascending
        self._filter_text = ""
        self._selected: set[str] = set()

    def compose(self) -> ComposeResult:
        yield self._path_bar
        yield self._file_list
        yield self._footer
        yield self._quick_search

    def on_mount(self) -> None:
        self._file_list.set_sort_indicator(self._sort_field, self._sort_ascending)
        self.refresh_listing()

    def on_data_table_cell_highlighted(self, event) -> None:
        self._update_footer()

    def on_data_table_row_highlighted(self, event) -> None:
        self._update_footer()

    def on_resize(self, event) -> None:
        self._update_footer()

    def _update_footer(self) -> None:
        """F1.5: listing totals, the selection summary, the cursor name and the
        volume's free/total space (queried on each listing refresh)."""
        selected_bytes = sum(e.size for e in self._entries if e.name in self._selected)
        name = self._file_list.selected_name
        width = self._footer.size.width or None
        self._footer.update(
            format_footer(
                listing_totals(self._entries),
                self._disk,
                selected_count=len(self._selected),
                selected_bytes=selected_bytes,
                cursor_name=name if name and name != ".." else None,
                width=width,
            )
        )

    @property
    def footer_text(self) -> str:
        return str(self._footer.content)

    def refresh_listing(self) -> None:
        """Reload the directory listing from the current path.

        On EACCES, ENOENT (vanished), or ENOTDIR (replaced by a file), keeps
        the previous listing and path, and shows an error dialog instead of
        silently displaying an empty panel.
        """
        try:
            entries = list_directory(
                self._current_path, show_hidden=self._show_hidden, strict=True
            )
        except OSError as exc:
            self._show_error(f"Cannot open {self._current_path}: {exc.strerror or exc}")
            return
        # A reload invalidates the search's match indexes (code review v1.1, finding 4).
        self.end_quick_search()
        self._reconcile_selection(entries)
        self._entries = entries
        self._disk = disk_space(self._current_path)
        self._render_entries()

    def _reconcile_selection(self, new_entries: list[FileEntry]) -> None:
        """Drop a selected name whose entry no longer matches what was
        selected — selection is keyed by bare filename only (no inode
        tracking available), so if an external process replaces a selected
        file with an unrelated same-named one between refreshes (e.g. while
        Ctrl+H or an external command triggers this same reload), the name
        alone can't tell them apart. `(is_dir, size, modified)` is the
        closest identity signal `FileEntry` already carries — a real
        replacement changes at least one of them; a merely-touched file
        staying selected is an acceptable, low-cost false negative next to
        silently operating on the wrong file's content (code review v0.3 #2).
        """
        if not self._selected:
            return
        old_by_name = {e.name: e for e in self._entries}
        new_by_name = {e.name: e for e in new_entries}
        for name in list(self._selected):
            old = old_by_name.get(name)
            new = new_by_name.get(name)
            if old is None or new is None:
                continue
            if (old.is_dir, old.size, old.modified) != (new.is_dir, new.size, new.modified):
                self._selected.discard(name)

    def set_show_hidden(self, value: bool) -> None:
        """Ctrl+H: toggle hidden-file visibility, preserving the cursor
        position where possible (falls back to the first row otherwise)."""
        if value == self._show_hidden:
            return
        self._show_hidden = value
        cursor_name = self._file_list.selected_name
        self.refresh_listing()
        if cursor_name:
            self._file_list.select_by_name(cursor_name)

    def _render_entries(self) -> None:
        sorted_entries = sort_entries(self._entries, self._sort_field, self._sort_ascending)
        if self._filter_text:
            ft = self._filter_text.lower()
            sorted_entries = [e for e in sorted_entries if ft in e.name.lower()]
        display_entries = [
            {
                "name": e.name,
                "size": "<DIR>" if e.is_dir else format_size(e.size),
                "modified": format_date(e.modified),
                "permissions": format_permissions(e.permissions),
                "is_dir": e.is_dir,
                "is_symlink": e.is_symlink,
                "highlight": self._highlight_rules.styles(e) if self._highlight_rules else None,
            }
            for e in sorted_entries
        ]
        self._file_list.load_directory(
            display_entries, self._current_path, selected=frozenset(self._selected)
        )
        self._path_bar.path = self._current_path
        self._update_footer()

    def set_highlight_rules(self, rules: RuleSet | None) -> None:
        """Use another highlighting rule set (or none) and re-render."""
        self._highlight_rules = rules
        self._render_entries()

    @property
    def highlight_rules(self) -> RuleSet | None:
        return self._highlight_rules

    def set_view_mode(self, mode: ViewMode) -> None:
        """Switch this panel's view mode (Brief/Full/Wide)."""
        self._file_list.set_view_mode(mode)
        self._update_footer()

    @property
    def view_mode(self) -> ViewMode:
        return self._file_list.view_mode

    def _show_error(self, message: str) -> None:
        # Widget.app raises NoActiveAppError (not None) when unmounted.
        if self.is_mounted:
            self.app.push_screen(ErrorDialog(message))

    def navigate_to(self, path: Path) -> None:
        """Navigate to a new directory. Stays on the previous path if it
        can't be opened (EACCES, vanished, replaced by a file, …)."""
        target = path.resolve()
        try:
            entries = list_directory(target, show_hidden=self._show_hidden, strict=True)
        except OSError as exc:
            self._show_error(f"Cannot open {target}: {exc.strerror or exc}")
            return
        self.end_quick_search()
        self._current_path = target
        self._entries = entries
        self._disk = disk_space(target)
        self._selected.clear()
        self._render_entries()

    def navigate_up(self) -> None:
        """Navigate up; cursor lands on the directory just left, on success."""
        parent = self._current_path.parent
        if parent == self._current_path:
            return
        child_name = self._current_path.name
        self.navigate_to(parent)
        if self._current_path == parent:
            self._file_list.select_by_name(child_name)

    @property
    def current_path(self) -> Path:
        return self._current_path

    def get_current_path(self) -> Path:
        return self._current_path

    def get_selected_files(self) -> list[Path]:
        """Selection-else-cursor: the input contract file operations (v0.4) consume.

        Sorted, not raw `set` iteration order — file operations process
        entries in this order (see mycom.fileops.plan.build_plan), and an
        arbitrary hash-based order would make cancellation and "which files
        got processed" unpredictable from the user's perspective.
        """
        if self._selected:
            return [self._current_path / name for name in sorted(self._selected)]
        name = self._file_list.selected_name
        if name and name != "..":
            return [self._current_path / name]
        return []

    def deselect(self, names: Iterable[str]) -> None:
        """Remove the given names from the selection (operations call this on success)."""
        for name in names:
            self._selected.discard(name)
        self._render_entries()

    @property
    def selected_names(self) -> frozenset[str]:
        return frozenset(self._selected)

    def replace_selection(self, names: Iterable[str]) -> None:
        """Overwrite the selection outright (e.g. Ctrl+U swapping it between panels)."""
        self._selected = set(names)
        self._render_entries()

    def toggle_selection_at_cursor(self) -> None:
        """Ins/Space: toggle the cursor entry's selection and move the cursor down."""
        name = self._file_list.selected_name
        if name is None:
            return
        if name != "..":
            if name in self._selected:
                self._selected.discard(name)
            else:
                self._selected.add(name)
        # Determine the next cursor target from the current (pre-rerender) layout,
        # then restore it by name after _render_entries() rebuilds the table.
        self._file_list.action_cursor_down()
        next_name = self._file_list.selected_name
        self._render_entries()
        if next_name:
            self._file_list.select_by_name(next_name)

    def select_by_mask(self, masks: MaskSet | str, select: bool) -> None:
        """Add (select=True) or remove (select=False) every entry matching
        `masks` (a compiled `MaskSet`, or a mask text compiled here — it may
        raise `MaskError`). `..` is never in `self._entries`, so it can never
        match."""
        if isinstance(masks, str):
            masks = compile_masks(masks)
        for entry in self._entries:
            if not masks.matches(entry.name):
                continue
            if select:
                self._selected.add(entry.name)
            else:
                self._selected.discard(entry.name)
        self._render_entries()

    def invert_selection(self) -> None:
        """Gray * / Alt+8: flip membership for every entry (".." is never in
        `self._entries`, so it can never be selected either way)."""
        for entry in self._entries:
            if entry.name in self._selected:
                self._selected.discard(entry.name)
            else:
                self._selected.add(entry.name)
        self._render_entries()

    # --- quick search (F1.1) ---------------------------------------------------

    @property
    def quick_search_active(self) -> bool:
        return self._qs_pattern is not None

    @property
    def quick_search_pattern(self) -> str:
        return self._qs_pattern or ""

    @property
    def quick_search_match_count(self) -> int:
        return len(self._qs_matches)

    def start_quick_search(self, first_char: str) -> None:
        """Alt+<char>: start a search with one character typed."""
        self._qs_pattern = ""
        self.extend_quick_search(first_char)

    def extend_quick_search(self, char: str) -> None:
        if self._qs_pattern is None:
            return
        self._set_quick_search_pattern(self._qs_pattern + char)

    def shorten_quick_search(self) -> None:
        """Backspace: drop the last character; an emptied pattern ends the search."""
        if self._qs_pattern is None:
            return
        if len(self._qs_pattern) <= 1:
            self.end_quick_search()
            return
        self._set_quick_search_pattern(self._qs_pattern[:-1])

    def quick_search_next(self) -> None:
        """Ctrl+Enter: the next match after the cursor, wrapping around."""
        if self._qs_pattern is None:
            return
        target = next_match(self._qs_matches, self._cursor_index())
        if target is not None:
            self._move_cursor_to_index(target)

    def end_quick_search(self) -> None:
        self._qs_pattern = None
        self._qs_matches = []
        self._quick_search.display = False

    def _set_quick_search_pattern(self, pattern: str) -> None:
        self._qs_pattern = pattern
        self._qs_matches = find_matches(self._file_list.display_names, pattern)
        target = landing(self._qs_matches, self._cursor_index())
        if target is not None:
            self._move_cursor_to_index(target)
        self._render_quick_search()

    def _cursor_index(self) -> int | None:
        name = self._file_list.selected_name
        if name is None or name == "..":
            return None
        try:
            return self._file_list.display_names.index(name)
        except ValueError:
            return None

    def _move_cursor_to_index(self, index: int) -> None:
        names = self._file_list.display_names
        if 0 <= index < len(names):
            self._file_list.select_by_name(names[index])

    def _render_quick_search(self) -> None:
        overlay = self._quick_search
        overlay.update(f"Search: {self._qs_pattern}  ({len(self._qs_matches)})")
        overlay.set_class(not self._qs_matches, "no-match")
        # The panel's last content row — over the footer, inside the frame.
        overlay.styles.offset = (1, max(0, self.content_size.height - 1))
        overlay.display = True

    @property
    def quick_search_overlay(self) -> Static:
        return self._quick_search

    @property
    def file_list(self) -> FileList:
        return self._file_list

    def activate(self) -> None:
        super().activate()
        self._path_bar.set_active(True)
        self._update_footer()

    def deactivate(self) -> None:
        super().deactivate()
        self._path_bar.set_active(False)
        self._update_footer()

    def set_sort(self, field: str) -> None:
        """Set sort field. If same field, toggle direction."""
        if self._sort_field == field:
            self._sort_ascending = not self._sort_ascending
        else:
            self._sort_field = field
            self._sort_ascending = True
        self._file_list.set_sort_indicator(self._sort_field, self._sort_ascending)
        self.refresh_listing()

    @property
    def sort_field(self) -> str:
        return self._sort_field

    @property
    def sort_ascending(self) -> bool:
        return self._sort_ascending

    def set_filter(self, text: str) -> None:
        """Set the quick filter text."""
        self._filter_text = text
        self.refresh_listing()

    def clear_filter(self) -> None:
        """Clear the quick filter."""
        self._filter_text = ""
        self.refresh_listing()

    @property
    def filter_text(self) -> str:
        return self._filter_text
