# MyCom Documentation

This folder documents the **actual, implemented code** — not the design.

## Status: v1.1 — File masks engine, quick search, highlighting

Dual panels navigate the filesystem with a data-driven keymap registry: Tab/Enter/Backspace
navigation, `Ctrl+U` panel swap (paths, cursor, **and selection**), cursor-restore on going up, an
error dialog instead of a silent-empty-panel on an unreadable/vanished/replaced directory,
resizable panels, three view modes (Brief/Full/Wide), and the four FAR sort keys with a header
direction glyph.

The Far classic palette lives in one theme file (`mycom/theme.py`) that every widget references
by CSS variable — no hard-coded colors anywhere. Every dialog is built on one keyboard-navigable
modal engine (`DialogKit`): Tab/arrow focus cycling (never stranding you in a text field),
underlined hotkey letters, Enter/Esc, stackable, no two buttons in one dialog sharing a hotkey.
The bottom key bar's ten F-key slots are generated from the same keymap registry that creates the
bindings, so a label can never drift from what a key actually does; unassigned slots render empty.

Per-panel selection (`Ins`/`Space`, mask select/deselect, invert) renders yellow and drives a live
footer count + size; `Ctrl+H` toggles hidden files globally, cursor-preserving. Panel paths, sort,
view mode, and the hidden toggle survive a restart — persisted to a versioned, WAL-mode SQLite
database (`mycom/state.py`) separate from the user-authored `config.toml`, with a graceful
fallback when a saved path has vanished.

Copy/Move (`F5`/`F6`), Mkdir (`F7`), Delete (`F8`), and in-place Rename (`Shift+F6`) run on a
background worker thread with live progress, a real Cancel button, and a six-choice conflict
dialog on a name collision — same-filesystem moves and renames are an instant `rename()`, a
cross-device move only deletes the source once the copy is verified. See
[Key Bindings](keybindings.md#file-operations-v04) for the full behavior.

A command-line prompt under the panels always shows the active panel's directory: typing routes
there (not to an in-panel filter), `cd` is intercepted with no subprocess spawned, and anything
else runs in a real PTY — the app hands over the whole terminal, so `vim`, `htop`, and
`git rebase -i` all get genuine full-screen control, with output teed into a bounded ring buffer
`Ctrl+O` recalls afterward. See
[Key Bindings](keybindings.md#command-line-and-console-v05) for the full behavior.

`F3` opens the cursor file in a read-only viewer that's instant at any size — windowed/mmap-backed,
it never loads a file whole, so a multi-gigabyte log opens and jumps to `End` as fast as a one-line
file. `F4` opens it in a `TextArea`-based editor with full undo/redo, EOL and trailing-newline
preservation on save, a Save/Discard/Cancel guard on a dirty quit, and a warning before overwriting
a file that changed on disk since it was opened; a binary or oversized file redirects to the viewer
instead. `Alt+F4` (or `[editor] external_default` in config) hands the file to `$EDITOR` instead,
the same `App.suspend()` mechanism the command line uses. See
[Key Bindings](keybindings.md#viewer-v06) for the full behavior.

One mask language serves every feature that matches names: `*.py;*.md|test_*` — `;`/`,`-separated
masks, an exclude section after `|`, `?`, `[a-z]` classes, `**` in path masks, case ignored (see
[File masks](masks.md)). The select/deselect dialogs use it and show a malformed mask with a caret
under the bad token. `Alt+<letter>` starts a quick search that jumps the cursor to matching names
as you type, with `Ctrl+Enter` cycling through matches. Names are coloured by FAR-style
highlighting groups loaded from a TOML rule file, and each panel's footer shows the listing
totals, the selection summary and the volume's real free/total space. See
[Key Bindings](keybindings.md#quick-search-v11) and
[Configuration](configuration.md#highlighting-rules).

See [Key Bindings](keybindings.md) (incl. selection, file operations, the command line/console,
the viewer/editor, the key bar, and the dialog keyboard model) and [Configuration](configuration.md)
(incl. persistence).

The AI command palette and Claude Code integration are not built yet — see `spec/roadmap.md` for
what ships in which phase.

As later roadmap phases ship, this section (and its pages) are updated to describe what
actually exists at that point — never what's planned.

The design lives in the repository's `spec/` folder:

- `spec/mission.md` — what MyCom is and its principles
- `spec/roadmap.md` — v0/v1/v2 phases with DoD and tests
- `spec/architecture.md` — components, invariants, package layout
- `spec/far-spec/` — the FAR-derived feature scope and acceptance criteria
