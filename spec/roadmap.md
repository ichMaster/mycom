# Roadmap — MyCom

Three versions, built in order: **v0 — MVP** ("it feels like Far") → **v1 — first public release** (the features
any orthodox-FM user expects) → **v2 — the AI layer** (command palette, Claude Code launch, context-aware
assistant, agent host). The AI layer is built after the complete file manager, and the first public release ships
without it (decided 2026-12-11, [feature-coverage.md](feature-coverage.md) Part 3 #12). Each phase lists its
**Status**, a **Goal**, a short description, **Tasks**, a **Definition of Done (DoD)** and its **Tests**, and ships
with the automated tests that encode its DoD (see [architecture.md](architecture.md) §Testing and CI).

The scope is not invented here: v0 implements **Phase 0** of the FAR-derived feature scan without its AI features,
v1 implements **Phase 1** without its AI features, and v2 implements the AI features of both (F0.17–F0.19,
F1.30–F1.37) — see [far-spec/PYTHON_TUI_PRODUCT_SCOPE.md](far-spec/PYTHON_TUI_PRODUCT_SCOPE.md) (§13 phase scopes)
and the per-feature acceptance criteria in [far-spec/PYTHON_TUI_PHASE0_SPEC.md](far-spec/PYTHON_TUI_PHASE0_SPEC.md)
(features `F0.x`) and [far-spec/PYTHON_TUI_PHASE1_SPEC.md](far-spec/PYTHON_TUI_PHASE1_SPEC.md) (features `F1.x`).
Maturity features (Phase 2: filters, custom columns, tree/info panels, SFTP, plugin API, AI rename, semantic
search, diff review, session manager) are specified in
[far-spec/PYTHON_TUI_PHASE2_SPEC.md](far-spec/PYTHON_TUI_PHASE2_SPEC.md) and deliberately kept out of this roadmap
until v2 ships.

**Versioning (`A.B.C`).** `A` = roadmap version (v0→0, v1→1, v2→2), `B` = phase within it, `C` = a post-release fix
on that phase. Roadmap phase `vA.B` → release `A.B.0`, tag `vA.B.0`; a fix after it bumps `C`. Releases are cut per
phase. Never bump a version without explicit confirmation; invoking `/release-version`, `/release-version-local`,
`/ship-phase`, `/ship-phase-local`, `/harden-findings --release` or `/harden-findings-local --release` is that
confirmation. The pre-pivot release `0.1.0` (old concept) approximately delivered the new v0.1 scope; the v0.1
retrofit therefore shipped as `0.1.1`, and the first fully new phase (v0.2) as `0.2.0`.

**Odd phases develop, even phases fix** (from v1 on). Every development phase `vA.B` (B odd) is followed by a
reserved phase `vA.B+1` that fixes what the agent validation and the human review of `vA.B` found, and each version
ends with a reserved phase that validates the whole version (v1.18, v2.8). A reserved phase opens once the
validation it depends on has been run. [validation-log.md](validation-log.md) records which validation files exist,
when they were run and which fix phase took the results. v0 predates the rule and keeps its numbers.

Some DoD items need a real terminal, a real Claude account or other people: those are **Manual (owner)** checks.
The owner performs or confirms them, and only then do they count as passed. Everything automated runs headless
through Textual's Pilot in temporary directories, with the LLM client mocked and the `claude` binary faked (no
network, no paid calls).

**Global acceptance criteria (apply to every phase):**
- Every function reachable with keyboard only; mouse optional.
- No user data lost by a failed or cancelled operation.
- UI never freezes: work > 100 ms runs async with visible progress.
- Works in an 80×24 terminal; truecolor with 256-color fallback.
- Cold start < 500 ms to interactive panels.

---

## Status

v0 is built: dual panels with three view modes, sorting, the panel swap and resize, all driven by the keymap
registry; the dialog kit, the Far theme and the key bar; the selection model, the hidden-files toggle and SQLite
persistence; copy, move, mkdir, delete and rename with progress, cancellation and the conflict dialog; the command
line with the PTY runner, `Ctrl+O` and cd-sync; the viewer and the editor with the `$EDITOR` escape hatch. v1 has
begun: v1.1 added the shared masks engine (selection dialogs with caret errors), quick search, highlighting groups
and the real panel footer. The latest release is `1.1.0`. The next phase is v1.2, the fixes from the v1.1
validation; then v1.3.

**Renumbered on 2026-12-11.** The AI layer moved out of v0 and v1 into a new v2, after the public release: v0.7 →
v2.1, v0.8 → v2.2, v1.9 → v2.3, v1.10 → v2.4; the new v1.9 is the public release itself, and the maturity set,
formerly "v2+", is now v3+. Implementation records written before that date (for example
[v0.2-issues.md](roadmap/implementation/v0.2-issues.md)) keep the old numbers.

**Renumbered on 2026-12-12.** Development phases moved to odd numbers and the even numbers are reserved for
validation fixes: v1.2 → v1.3, v1.3 → v1.5, v1.4 → v1.7, v1.5 → v1.9, v1.6 → v1.11, v1.7 → v1.13, v1.8 → v1.15,
v1.9 → v1.17, v2.2 → v2.3, v2.3 → v2.5, v2.4 → v2.7; v1.1 and v2.1 keep their numbers. References to the moved
phases were updated everywhere, implementation records included, so deferred findings keep pointing at the
right phase.

| Phase | Title | Status | Release |
|---|---|---|---|
| v0.1 | Panel core retrofit | ✅ completed | `v0.1.1` (2026-08-02) |
| v0.2 | Dialog kit, Far theme, key bar | ✅ completed | `v0.2.0` (2026-08-02) |
| v0.3 | Selection model, hidden files, SQLite persistence | ✅ completed | `v0.3.0` (2026-08-03) |
| v0.4 | File operations | ✅ completed | `v0.4.0` (2026-08-03) |
| v0.5 | Command line, execution, cd-sync | ✅ completed | `v0.5.0` (2026-08-03) |
| v0.6 | Viewer and editor | ✅ completed | `v0.6.0` (2026-08-03), `v0.6.1` (2026-08-03) |
| v1.1 | File masks engine, quick search, highlighting | ✅ completed | `v1.1.0` (2026-12-11) |
| v1.2 | v1.1 validation fixes | 🔒 reserved | — |
| v1.3 | Locations menu, auto-refresh, clipboard, mouse | ⏳ planned | — |
| v1.4 | v1.3 validation fixes | 🔒 reserved | — |
| v1.5 | Resilient file operations | ⏳ planned | — |
| v1.6 | v1.5 validation fixes | 🔒 reserved | — |
| v1.7 | Histories, completion, command-line niceties | ⏳ planned | — |
| v1.8 | v1.7 validation fixes | 🔒 reserved | — |
| v1.9 | Viewer and editor II | ⏳ planned | — |
| v1.10 | v1.9 validation fixes | 🔒 reserved | — |
| v1.11 | Find file and content search | ⏳ planned | — |
| v1.12 | v1.11 validation fixes | 🔒 reserved | — |
| v1.13 | Archives | ⏳ planned | — |
| v1.14 | v1.13 validation fixes | 🔒 reserved | — |
| v1.15 | Menus, themes, help | ⏳ planned | — |
| v1.16 | v1.15 validation fixes | 🔒 reserved | — |
| v1.17 | Public release | ⏳ planned | — |
| v1.18 | v1 validation | 🔒 reserved | — |
| v2.1 | AI foundation: provider config + command palette | ⏳ planned | — |
| v2.2 | v2.1 validation fixes | 🔒 reserved | — |
| v2.3 | Open Claude Code here | ⏳ planned | — |
| v2.4 | v2.3 validation fixes | 🔒 reserved | — |
| v2.5 | AI II: chat sidebar, explain/summarize, smart selection, guardrails | ⏳ planned | — |
| v2.6 | v2.5 validation fixes | 🔒 reserved | — |
| v2.7 | Claude Code II: headless runner and Agent SDK embedding | ⏳ planned | — |
| v2.8 | v2 validation | 🔒 reserved | — |

---

## v0 — MVP: "it feels like Far"

The bar for v0 is emotional, not just functional: a FAR user sits down and their hands already know what to do.
Dual panels with views, sorting and selection; F5/F6/F7/F8 with real progress and conflict handling; a command line
with cd-sync that runs vim cleanly; a viewer that opens a 1 GB log instantly; a basic editor with a `$EDITOR`
escape hatch; the key bar, the dialog kit, the Far-blue theme; SQLite persistence. Everything implements the
acceptance criteria of `F0.1–F0.16` in the Phase 0 spec; the Phase 0 AI features — the **AI command palette**
(F0.18) and **"Open Claude Code here"** (F0.19), with provider config (F0.17) — moved to v2. Depends on: nothing —
this is the foundation.

### v0.1 — Panel core retrofit

**Status:** ✅ completed — released `v0.1.1` on 2026-08-02. Records: [issues](roadmap/implementation/v0.1-issues.md)
· [execution report](roadmap/implementation/v0.1-execution-report.md) ·
[code review](roadmap/implementation/v0.1-code-review.md). Two v0.1 items were finished in v0.3, once the selection
model and state DB existed: the selection part of the `Ctrl+U` swap and persistence of the panel split.

**Goal:** the existing panel code fully meets the Phase 0 acceptance criteria for navigation, views, and sorting —
and every feature is actually reachable from the keyboard.

The pre-pivot codebase already renders dual panels, navigates, sorts, and filters — but key handling is minimal,
config is loaded and ignored, and the integration tests bypass the keyboard. This phase closes the gap between
"code exists" and "feature works" (F0.1 navigation, F0.2 column views, F0.3 sorting) and lays the two foundations
everything else reuses: a data-driven keymap registry and structured logging.

**Tasks:**
- Keymap registry: one data structure mapping action → key(s) → context, feeding both Textual bindings and (later)
  the key bar; config `[keybindings]` overrides applied. No hard-coded keys in widgets.
- Wire the config: `show_hidden`, `default_sort`, `default_sort_direction` flow into panel construction; delete
  dead config paths.
- F0.1: `Ctrl+U` panel swap (paths, cursors, selections); cursor lands on the child directory when going up;
  unreadable directory (EACCES) → error dialog, stay in place (surface the error instead of the current silent
  empty panel). *(selection swap landed in v0.3)*
- Panel resize: `Ctrl+Left`/`Ctrl+Right` shift the split (30/50/70), persisted with panel state — the scope §1
  "resize" part absent from F0.1's criteria, owned here by decision ([feature-coverage.md](feature-coverage.md)
  Part 3). *(persistence landed in v0.3)*
- F0.2: three view modes — Brief / Full / Wide (`Ctrl+1/2/3`), `<DIR>` size column, symlink marking, `…` truncation
  with full name in the panel footer.
- F0.3: sort keys `Ctrl+F3/F4/F5/F6` with direction toggle, dirs-first invariant, sort glyph (`▲`/`▼`) in the
  header; sorting stays a pure function in `operations/sort.py`.
- Structured logging (`logging`, env-configurable level/file) wired through app startup — invaluable for debugging
  a TUI, cheap now, painful later.
- Pilot-driven integration tests: every acceptance check above exercised through key presses, not direct method
  calls.

**DoD:** all F0.1–F0.3 acceptance boxes check when driven from the keyboard; a 10,000-entry directory navigates
with no perceptible lag; config edits visibly change behavior at next start.

**Tests:** unit — keymap resolution/overrides, sort purity (unicode fixtures), view-mode formatting; integration
(Pilot) — Tab/Ctrl+U/Enter/Backspace flows, EACCES dialog, cursor-restore on go-up.

### v0.2 — Dialog kit, Far theme, key bar

**Status:** ✅ completed — released `v0.2.0` on 2026-08-02. Records: [issues](roadmap/implementation/v0.2-issues.md)
· [execution report](roadmap/implementation/v0.2-execution-report.md) ·
[code review](roadmap/implementation/v0.2-code-review.md).

**Goal:** one reusable modal engine and the exact FAR look — the visual and interactive foundation every later
phase builds on.

Implements F0.15 (dialog engine & theme) and F0.14 (key bar). The palette is already applied ad-hoc; this phase
moves every color into one theme file and rebuilds the existing dialogs on the kit.

**Tasks:**
- Dialog kit: framed modal with title, text, inputs, button row; `Tab`/arrows focus cycling, hotkey letters,
  `Enter` = default, `Esc` = cancel; dialogs stack (error over progress).
- Rebuild `ConfirmDialog` / `InputDialog` / `ProgressDialog` on the kit; audit: zero ad-hoc modal code remains.
- Theme file: the FAR palette (from `colormix.cpp`/`palette.cpp`, confirmed against a live FAR screenshot) as the
  single source of color — no hard-coded colors anywhere; 256-color fallback table.
- Key bar (F0.14): 10 labeled slots generated from the keymap registry per context (panels / viewer / editor /
  dialog); unassigned slots empty; mouse click triggers the key.
- Panel footer per the reference layout: item count, selection summary, free space placeholder.

**DoD:** all Phase 0 dialogs run on the kit; key-bar labels are generated (drift impossible); the app renders
correctly on truecolor and 256-color terminals.

**Tests:** unit — keymap → key-bar label generation, theme fallback mapping; integration (Pilot) — dialog focus
order, Esc-cancels-safely, stacked dialogs.

### v0.3 — Selection model, hidden files, SQLite persistence

**Status:** ✅ completed — released `v0.3.0` on 2026-08-03. Records: [issues](roadmap/implementation/v0.3-issues.md)
· [execution report](roadmap/implementation/v0.3-execution-report.md) ·
[code review](roadmap/implementation/v0.3-code-review.md).

**Goal:** the selection model that drives all file operations, plus state that survives a restart.

Implements F0.4 (selection), F0.5 (hidden toggle), F0.16 (persistence). Selection is the input contract of every
F5/F6/F8 operation, so it lands before them.

**Tasks:**
- Selection: `Ins` and `Space` toggle + move down; `Gray +`/`Gray -` (fallback `Alt+=`/`Alt+-`) mask
  select/deselect dialogs (glob list, case-insensitive); `Gray *` (fallback `Alt+8`) invert; select-all via mask
  `*` (decision: no separate key); `..` never selectable; yellow rendering + footer `N selected (X MB)`.
- Selection semantics: per-panel, survives sort/view changes, resets on directory change; operations consume
  selection-else-cursor and deselect processed entries on success.
- `Ctrl+H` hidden toggle, global, cursor-preserving.
- State DB: SQLite (WAL) at the platform config dir; schema versioning + migrations; debounced writes, final flush
  on exit; corrupt/missing DB → recreate, never block startup. Stored: per-panel path, sort, view mode, hidden
  toggle, window state; history tables created (filled in v1).
- Fallback for a vanished panel path: nearest existing ancestor, then `$HOME`.

**DoD:** select-3-delete-3 flow works end-to-end; restart restores both panels' paths, sort, view, hidden state;
kill-9 never corrupts the DB.

**Tests:** unit — selection invariants (invert excludes `..`, reset rules), mask matching, DB migration from empty
and from v-1 schema; integration — restart round-trip, kill-during-write recovery.

### v0.4 — File operations

**Status:** ✅ completed — released `v0.4.0` on 2026-08-03. Records: [issues](roadmap/implementation/v0.4-issues.md)
· [execution report](roadmap/implementation/v0.4-execution-report.md) ·
[code review](roadmap/implementation/v0.4-code-review.md).

**Goal:** F5/F6/F7/F8 with real progress, cancellation, and conflict handling — the hardest MVP piece, done to
FAR's standard.

Implements F0.6 (copy/move), F0.7 (mkdir), F0.8 (delete), F0.9 (rename), F0.10 (conflict dialog). All operations
run as async workers over a task plan; the UI stays responsive; cancel never corrupts anything.

**Tasks:**
- Operation engine: walk → plan (count, total bytes) → execute in a worker with per-file + total progress (bytes,
  speed, ETA), `Esc` cancel at chunk boundaries.
- Copy (F5): target pre-filled with passive panel dir; recursive; `shutil.copystat` metadata; symlinks copied as
  symlinks; copy-onto-itself/into-own-subdir refused.
- Move (F6): same-FS = instant `rename()`; cross-device = copy + verified delete (source removed only after its
  copy fully succeeded).
- Mkdir (F7): nested `a/b/c`; cursor lands on the new directory.
- Delete (F8): permanent, confirmation (stronger for non-empty dirs), read-only prompt, progress for large trees,
  cursor to next survivor.
- Rename (Shift+F6): in-place dialog, stem pre-selected; conflict path shared with move.
- Conflict dialog (F0.10): both files' size/mtime with the newer marked; Overwrite / Skip / Rename / Overwrite All
  / Skip All / Cancel; "All" scoped to the operation; dir-over-dir merges, file-over-dir refused.
- Passive panel refresh on completion.

**DoD:** a 1 GB tree copies byte-identical with preserved mtimes and live progress; cancelled cross-device move
leaves the source intact; the scripted 10-conflict fixture exercises all six choices correctly.

**Tests:** unit — plan builder, conflict policy state machine, same-FS detection; integration —
copy/move/delete/rename fixtures incl. cancellation mid-tree, read-only delete, merge conflicts (tmpfs fixtures, no
mocks).

### v0.5 — Command line, execution, cd-sync

**Status:** ✅ completed — released `v0.5.0` on 2026-08-03. Records: [issues](roadmap/implementation/v0.5-issues.md)
· [execution report](roadmap/implementation/v0.5-execution-report.md) ·
[code review](roadmap/implementation/v0.5-code-review.md).

**Goal:** the shell is one keystroke away and panels always follow the shell — the orthodox-FM covenant.

Implements F0.11. Printable characters type into the command line (FAR behavior); `Enter` runs the command in a PTY
on a full-screen console surface where interactive programs (vim, htop, `git rebase -i`) work; on exit, panels
return and refresh.

**Tasks:**
- Command line widget under the panels: prompt shows active panel CWD; printable keys route here, navigation keys
  stay with the panel.
- PTY runner (script-style passthrough): child gets the real terminal semantics; output tee'd into a ring buffer
  (100k-line safe); `Press any key` on exit (skipped when no output); non-zero exit code surfaced.
- `Ctrl+O`: toggle panels / last console output.
- `cd` interception (incl. `~`, quoted paths): changes the active panel directory with no subprocess; errors
  inline.
- cd-sync both ways: panel navigation updates the prompt; process CWD is always the active panel dir.
- Both panels refresh listings after any external command returns.

**DoD:** `vim file` round-trips cleanly back to panels showing the new mtime; `cd /tmp` is instant with no spawn; a
100k-line command neither hangs nor exhausts memory.

**Tests:** unit — cd parser (quoting, `~`), ring buffer; integration — scripted PTY sessions (non-interactive),
`Ctrl+O` recall, exit-code surfacing; manual matrix — vim/htop under tmux and plain terminal on macOS + Linux.

### v0.6 — Viewer and editor

**Status:** ✅ completed — released `v0.6.0` on 2026-08-03. Records: [issues](roadmap/implementation/v0.6-issues.md)
· [execution report](roadmap/implementation/v0.6-execution-report.md) ·
[code review](roadmap/implementation/v0.6-code-review.md). The end-of-run HARDEN sweep shipped as `0.6.1`
(2026-08-03).

**Goal:** `F3` opens anything instantly; `F4` edits safely; `$EDITOR` is always there.

Implements F0.12 (viewer) and F0.13 (editor). The viewer never loads a whole file; the editor is Textual `TextArea`
with the guards that make it trustworthy — and the escape hatch that keeps scope honest.

**Tasks:**
- Viewer: windowed reads/mmap; UTF-8 with `errors="replace"`, latin-1 fallback; arrows/PgUp/PgDn/Home/`End`-to-EOF
  instant; `F2` wrap toggle preserving position; `F6` → editor; status bar (name, size, offset, %).
- Editor: `TextArea`-based; undo/redo; `F2` save, `Shift+F2` save-as; modified-guard on close
  (Save/Discard/Cancel); EOL style (LF/CRLF, dominant-mixed) detected and preserved; trailing-newline preserved;
  UTF-8 only with binary refusal → viewer; >10 MB redirect → viewer.
- External-change guard: file touched on disk since open → warn before save.
- `Alt+F4` opens `$EDITOR` (suspend → run → resume → refresh); config `editor.external_default` makes `F4` do this.
- Key bar contexts for viewer and editor.

**DoD:** 1 GB log opens < 300 ms with bounded RSS; CRLF round-trip produces no spurious diff; quitting dirty always
prompts; `$EDITOR` round-trip works in tmux.

**Tests:** unit — EOL detection/preservation, window paging math, binary detection; integration — view/edit/save
round-trips on fixtures (huge file, CRLF, mixed EOL, binary), external-modification guard.

---

## v1 — First public release: the orthodox-FM expectation bar

v0 makes it feel like Far; v1 makes it *complete enough to publish*: the shared masks engine, quick search,
highlighting, the locations menu, auto-refresh, the clipboard and the mouse; trash, error recovery and the
attributes dialog; histories, completion and associations; hex, encodings, search, syntax colour and quick view in
the viewer and editor; find file; archives; the F9 menus and themes — and the release itself (v1.17). Scope: the
Phase 1 column of the product scope (§13) without its AI features (F1.30–F1.37, now v2), with each feature's
acceptance criteria in [far-spec/PYTHON_TUI_PHASE1_SPEC.md](far-spec/PYTHON_TUI_PHASE1_SPEC.md). Depends on: all
of v0.

**Success criterion:** a FAR Manager user does a full working day in MyCom — navigate, copy, view, edit, search,
archives — without opening the documentation, and at least three external testers confirm it on their own
machines (the Phase 1 exit gate). The release installs with `uv tool install mycom` / `pipx install mycom` on a
clean macOS and Linux machine.

**Out of scope for v1:**
- Every AI and Claude Code feature (v2): the command palette, "Open Claude Code here", the chat sidebar,
  explain/summarize, smart selection, the headless runner and the Agent SDK session. The `[llm]` config section
  stays unused.
- The maturity set (v3+): panel filters, custom columns, tree/info panels, the window stack, the settings UI and
  keybinding editor, folder compare, the temp panel, SFTP, the background operation queue, the plugin API, owner
  and group changes (the attributes dialog shows them greyed out), drag and drop.
- Windows as a first-class platform: it stays best-effort, and its limitations are listed in the release notes.

### v1.1 — File masks engine, quick search, highlighting

**Status:** ✅ completed — released `v1.1.0` on 2026-12-11. Records: [issues](roadmap/implementation/v1.1-issues.md) · [execution report](roadmap/implementation/v1.1-execution-report.md) · [code review](roadmap/implementation/v1.1-code-review.md).
The owner's manual check in a real terminal (80×24 and 200 columns, `Ctrl+Enter`) is still open.

**Goal:** one masks implementation for every feature that matches names, and panels that feel alive: type-to-jump
and colour groups.

Implements F1.20 (masks engine), F1.1 (quick search), F1.2 (highlighting groups) and F1.5 (panel footer). The
masks engine is the gate of this phase: highlighting uses it here, find file (v1.11), associations (v1.7), the
recursive attributes dialog (v1.5) and smart selection (v2.5) use it later.

**Tasks:**
- `mycom/utils/masks.py` grows from the v0.3 `match_any` helper into the engine: `;`- or `,`-separated globs,
  an exclude section after `|` (`*|*.bak;*~`), `?` and `[a-z]` classes, case-insensitive by default,
  path-relative `**` (`src/**/*.py`); `compile_masks(text) -> MaskSet` compiles once to a predicate; a malformed
  mask raises `MaskError` with the column of the bad token. The grammar is documented in `docs/masks.md`.
- The select/deselect-by-mask dialogs (`Gray +` / `Gray -`) use the engine and show a malformed mask inline with
  a caret under the bad token; the dialog stays open.
- Quick search: `Alt+<letter>` starts an incremental search in the active panel; an overlay on the bottom border
  of the panel frame shows `Search: rep` and the match count; prefix match, case-insensitive, `*` allowed inside
  the pattern; `Ctrl+Enter` cycles to the next match with wrap-around; `Backspace` shortens the pattern;
  `Esc` or a navigation key ends it and letters go to the command line again. No match: the overlay turns red,
  the cursor stays put.
- Highlighting groups: rules as data — a shipped `mycom/data/highlight.toml` and an optional user
  `~/.config/mycom/highlight.toml` that replaces it. A rule is masks plus attribute predicates (directory,
  symlink, executable, hidden, broken link) and a colour pair (normal, selected) named by theme keys; the first
  matching rule wins. The shipped set follows FAR: directories white bold, executables green, archives magenta,
  temporary files brown, hidden files dimmed, broken links red. Rules are compiled once per load; an invalid file
  logs a warning, shows a one-line notice and falls back to the shipped set.
- Panel footer: listing totals (`128 files, 14 dirs, 2.3 GB`), the selection summary when there is one, and the
  free/total space of the panel's volume (`shutil.disk_usage`); refreshed after every operation; at narrow widths
  the totals drop out before the free space.
- New keys go into the keymap registry (`keymap.py`); new colours into `theme.py` — no key or colour in widget code.

**DoD:**
- With the shipped rules, a fixture directory renders with exactly the FAR-style colours in both panels, selected
  and unselected.
- `Alt+r`, `e` lands on the first `re…` entry of a 10,000-entry directory with no perceptible lag; `Ctrl+Enter`
  cycles through all matches and wraps.
- The same mask string selects the same entries in the selection dialog and in highlighting (one engine).
- A malformed mask in the selection dialog shows the caret error; a broken `highlight.toml` falls back to the
  shipped rules with a notice and no crash.
- The footer's free space matches `df` within rounding.
- (Manual, owner) In a real terminal at 80×24 and at 200 columns the highlighting, the quick-search overlay and
  the footer read correctly in the Far classic theme.

**Tests:** unit — the masks grammar, at least 50 cases (includes and excludes, classes, `**`, unicode names, case
rules, error columns); rule resolution order and attribute predicates; the shipped rule file parses; footer
formatting and the narrow-width order; a 10,000-name match per mask set, measured and reported, not asserted;
integration (Pilot) — quick search start, narrow, cycle, no-match and exit flows; the mask dialog's inline error;
highlight colours read back from the rendered rows; lint green.

### v1.2 — v1.1 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.1 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.1 found, before the next
development phase builds on it.

**Known so far:** VIS-02 (the panel footer and list move up one row while quick search is open) and VIS-03 (a
horizontal scrollbar under the file list at 80×24), both seen while the v1.1 validation file was written.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.1-validation.md](roadmap/implementation/v1.1-validation.md) and every problem noted in a Comments line of
[v1.1-human-review.md](roadmap/implementation/v1.1-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.2.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.3 — Locations menu, auto-refresh, clipboard, mouse

**Status:** ⏳ planned.

**Goal:** the panels talk to the outside world: volumes and locations, live filesystem changes, the system
clipboard, and the mouse.

Implements F1.4 (locations menu), F1.6 (auto-refresh), F1.26 (clipboard) and F1.25 (mouse). It starts the two
packages ARCHITECTURE §Package layout reserves: `mycom/platform/` (the only OS-conditional code) and
`mycom/fs/` (watchers).

**Tasks:**
- `mycom/platform/locations.py`: mount points with filesystem type and free space (Linux: `/proc/self/mounts`;
  macOS: `getmntinfo` via `os`/`mount` output), each probed asynchronously with a timeout so a stale network
  mount is marked unavailable instead of hanging; `~`, `/`, and the user folders (XDG `user-dirs.dirs` on Linux,
  `~/Desktop`, `~/Documents`, `~/Downloads` on macOS); bookmarks from a `[bookmarks]` config table, read-only.
- The locations menu, `Alt+F1` (left panel) and `Alt+F2` (right panel), on the dialog kit: type-to-filter, `Enter`
  changes only that panel's directory; it opens in under 100 ms because probes fill in after it is shown.
- `mycom/fs/watch.py` (new dependency `watchdog`): one observer per visible directory; events are marshalled to
  the UI loop (`call_from_thread`, the single-writer rule) and debounced (200 ms, injected clock); a refresh keeps
  the cursor on the same name and the selection by name (vanished entries drop out, as the v0.6.1 reconciliation
  already does); bursts coalesce into a bounded number of refreshes; when native watching fails (an inotify
  limit, some network filesystems) the panel falls back to polling (`[general] poll_interval`, default 2 s) with
  a one-time notice; watching pauses while a file operation runs in that directory.
- `mycom/platform/clipboard.py` (new dependency `pyperclip`): `Ctrl+Ins` copies the selected names (one per line),
  `Alt+Shift+Ins` their full paths; `Shift+Ins` pastes into the command line and dialog inputs; the editor's
  `Ctrl+X`/`Ctrl+C`/`Ctrl+V` use the system clipboard and keep the buffer's EOL style on paste. With no native
  clipboard (SSH without a display) the copy goes out as an OSC 52 sequence.
- Mouse audit and fixes: click focuses a panel and moves the cursor, double-click acts as `Enter`, the wheel
  scrolls panels, viewer and editor, right-click toggles the selection of an entry, key-bar slots, dialog
  buttons and inputs are clickable, a click in the viewer or editor positions the cursor. `[general] mouse =
  false` turns the mouse off for terminals where it fights native text selection.

**DoD:**
- `touch x` in another terminal makes `x` appear in the panel within 500 ms with no key pressed; the cursor stays
  on its file and the selection survives except deleted entries.
- A script creating 1,000 files per second causes a few refreshes, not a thousand, and the UI stays responsive.
- A failing watcher falls back to polling with one notice.
- (Manual, owner) The locations menu lists the mounted volumes with correct free space on macOS and on Linux; with
  an unreachable network mount it still opens at once and marks that entry unavailable.
- (Manual, owner) `Ctrl+Ins` and `Alt+Shift+Ins` reach `pbpaste` on macOS and `wl-paste`/`xclip -o` on Linux; over
  SSH without X forwarding the names arrive in the local clipboard through OSC 52 (iTerm2).
- (Manual, owner) Every listed mouse interaction works in iTerm2, GNOME Terminal and inside tmux with mouse mode
  on; with `mouse = false` the app is fully usable from the keyboard.

**Tests:** unit — mount-table parsing from Linux and macOS fixtures, the probe timeout with a fake slow probe, user
folders resolution, debounce and coalescing with a fake clock, cursor and selection preservation across a
refresh, the polling fallback when the observer raises, the OSC 52 sequence; integration (Pilot) — a real watchdog
observer on a temporary directory (files created and deleted during the session), the `Alt+F1`/`Alt+F2` flows,
clipboard copy and paste through a fake backend, clicks and wheel through `Pilot.click`/`scroll`; lint green.

### v1.4 — v1.3 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.3 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.3 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.3-validation.md](roadmap/implementation/v1.3-validation.md) and every problem noted in a Comments line of
[v1.3-human-review.md](roadmap/implementation/v1.3-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.4.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.5 — Resilient file operations

**Status:** ⏳ planned.

**Goal:** file operations with FAR's error manners: delete goes to the trash, a failing file asks instead of
aborting the run, and permissions are editable.

Implements F1.7 (trash-aware delete), F1.8 (error recovery) and F1.9 (attributes dialog), and pins the F0.6
metadata preservation with explicit tests.

**Tasks:**
- `mycom/platform/trash.py` (new dependency `send2trash`): `F8` moves to the OS trash by default; `Shift+Del`
  deletes permanently (the Far key, replacing the earlier `Shift+F8` plan); `[general] delete_to_trash` inverts the
  default. The confirmation says "Move to Trash", and "Delete permanently" in red for the permanent path. A volume
  without trash support falls back to permanent deletion and the dialog says so before anything is deleted. Large
  selections show progress and can be cancelled.
- Error recovery in `mycom/fileops/`: a per-file `OSError` during copy, move or delete (permission denied, file
  busy, disk full, name too long, vanished source) no longer ends the run with the v0.4 error dialog; a
  `RecoveryPolicy` beside `ConflictPolicy` (`fileops/policy.py`) asks through a dialog — **Retry · Skip · Skip All ·
  Cancel** — showing the OS error text and the path. "Skip All" applies to the same error class (errno) for the
  rest of this operation only. Skipped files are collected and listed in a summary dialog at the end, as copyable
  text. On disk full, a partial target file is removed on Skip or Cancel; Cancel during recovery behaves like an
  operation cancel (sources intact). The policy seam change updates ARCHITECTURE §File operations and its contract
  test.
- The attributes dialog, `Ctrl+A`, for the cursor file or the selection: a POSIX rwx grid for user, group and
  other, setuid/setgid/sticky, an octal field kept in sync both ways, owner and group shown greyed out with a
  hint (changing them is v3+), mtime and atime as ISO fields with a "now" button. With several files the
  checkboxes are tri-state (set / clear / leave); "recurse into subdirectories" takes separate file and directory
  masks (v1.1 engine) and runs on the operation engine with progress and cancel. The panel shows the result at
  once.
- Metadata preservation on copy and move (mtime, permission bits) pinned by tests; any gap found is fixed here.

**DoD:**
- Copying a tree of 100 files with one unreadable file and choosing Skip copies 99 and lists the one in the summary.
- Retry after fixing the permission in another terminal succeeds and the run continues.
- A copy that runs out of space leaves no truncated target after Skip or Cancel.
- Tri-state "leave" leaves differing bits untouched on a mixed fixture; a recursive change honours the file and
  directory masks; mtime edits round-trip to the second.
- (Manual, owner) A file deleted with `F8` is restorable from the macOS Trash and from the GNOME Files trash;
  `Shift+Del` bypasses the trash with the red dialog.
- (Manual, owner) On Linux, a copy onto a 1 MB tmpfs (`mount -t tmpfs -o size=1m`) reaches disk full, offers
  recovery, and leaves no partial file on Skip.

**Tests:** unit — the recovery state machine (each error class, Retry, Skip, Skip All scoped to one errno and one
operation, Cancel), the skipped-files summary, the tri-state bit arithmetic and octal/grid sync, trash routing with
a fake trash backend (supported and unsupported volume); integration — an EACCES fixture mid-copy, Retry after a
chmod, an injected ENOSPC writer (partial target removed), recursive chmod with masks, copy and move preserving
mtime and mode, the `Ctrl+A` dialog through key presses; tests that depend on permission bits skip when run as
root (the cloud VM) and run locally; lint green.

### v1.6 — v1.5 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.5 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.5 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.5-validation.md](roadmap/implementation/v1.5-validation.md) and every problem noted in a Comments line of
[v1.5-human-review.md](roadmap/implementation/v1.5-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.6.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.7 — Histories, completion, command-line niceties

**Status:** ⏳ planned.

**Goal:** the command line gets a memory and the keys every FAR user's fingers expect.

Implements F1.10 (command history), F1.22 (folder, file and dialog-input histories), F1.12 (completion), F1.11
(name/path insertion and environment expansion) and F1.13 (file associations).

**Tasks:**
- State DB migration 2 (`mycom/state.py`): `file_history` (path, mode view/edit) and `input_history` (field key,
  value) beside the existing `command_history` and `folder_history`; `used_at` indexes; one capped LRU per store
  (`[history] max_entries`, default 1,000); duplicates collapse to the most recent use; pinned entries never
  expire.
- Command history: every executed command is recorded, except commands starting with a space
  (`[history] ignore_space`, default on). `Ctrl+E` / `Ctrl+X` step back and forward through it in the command line;
  `Alt+F8` opens the history dialog: substring filter as you type, `Enter` executes, `Shift+Enter` inserts without
  executing, `Del` removes, `Ins` pins.
- Folder history (`Alt+F12`, jump; a vanished folder falls back to its nearest existing ancestor), viewed and
  edited files (`Alt+F11`, reopen in the mode last used), and input history on every history-enabled dialog input
  (`Ctrl+Down` opens a dropdown): the dialog kit's input gains a `history_key`, and every input shipped so far gets
  one (copy and move targets, masks, mkdir, rename). One "Clear histories" command empties all four stores.
- Completion: `Tab` on a non-empty command line completes the first token from executables on `PATH` (scanned once,
  cached, rescanned when `PATH` changes) and shell builtins, and later tokens from files relative to the active
  panel, directories with a trailing `/`; quoting inside a token is honoured (`"My Do` → `"My Documents/`); hidden
  files only when the prefix starts with `.`; several matches open an inline dropdown (arrows, `Enter`, `Esc`
  leaves the line untouched). On an empty command line `Tab` still switches panels (a documented deviation from
  Far).
- Insertion keys: `Ctrl+Enter` inserts the cursor file's name, `Ctrl+F` its full path, `Ctrl+[` / `Ctrl+]` the left
  and right panel paths; quoted for the shell (`shlex.quote`), appended with a separating space. Most terminals
  send `Ctrl+[` as `Esc`: the phase defines fallback keys for the panel paths and records the choice in the
  decision of its issues.
- Environment expansion: the `cd` interceptor (`console/cd.py`) expands `$VAR`, `${VAR}` and `~`; commands for the
  shell pass through unchanged.
- Associations (`Enter` on a non-executable file): ordered rules in a `[[associations]]` config table, mask
  (v1.1) → action: internal viewer, internal editor, a command template (`{file}`, `{dir}`, quoted) run through the
  console pipeline, or the OS default opener (`mycom/platform/open.py`: `open` on macOS, `xdg-open` on Linux,
  started without blocking the TUI). The shipped table: media and documents → OS default, unknown text → internal
  viewer; archives → archive panel is added in v1.13. `Shift+Enter` always uses the OS default. A rule whose program
  is missing shows an error dialog naming the rule.

**DoD:**
- Histories survive a restart, ordered by recency with duplicates collapsed; a space-prefixed command is absent
  from the DB; `Alt+F8` with 10,000 entries opens and filters instantly.
- `Alt+F12` jumps to a visited folder; `Alt+F11` reopens a file in the mode it was last used; every input dialog
  offers `Ctrl+Down` history (audit list in the issues); "Clear histories" empties all four tables.
- `./scr<Tab>` completes `./script.sh`; an ambiguous prefix opens the dropdown; `Esc` leaves the line unchanged.
- `Ctrl+Enter` on `my file's.txt` inserts a correctly quoted name; `cd $HOME/proj` changes directory.
- `Enter` on `.log` opens the internal viewer; a custom rule `*.md → glow {file}` runs with correct quoting; a rule
  for a missing program shows the error dialog.
- (Manual, owner) `Enter` on a `.png` opens the OS image viewer on macOS and Linux and the TUI stays responsive;
  `Shift+Enter` bypasses a rule.

**Tests:** unit — the history store (dedup, LRU cap, pin, ignore-space, migration 2 from schema 1 and from empty),
completion candidates (PATH cache, quoting mid-token, hidden prefix rule), shell quoting of inserted names,
`cd` expansion, association resolution order and template quoting; integration (Pilot) — `Ctrl+E`/`Ctrl+X`,
the `Alt+F8`/`Alt+F12`/`Alt+F11` dialogs, `Ctrl+Down` on a dialog input, `Tab` completion and dropdown, the
insertion keys, `Enter` through an association with a fake opener; lint green.

### v1.8 — v1.7 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.7 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.7 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.7-validation.md](roadmap/implementation/v1.7-validation.md) and every problem noted in a Comments line of
[v1.7-human-review.md](roadmap/implementation/v1.7-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.8.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.9 — Viewer and editor II

**Status:** ⏳ planned.

**Goal:** the viewer and the editor become daily tools: hex, encodings, search, syntax colour, and a quick view
of the file under the cursor.

Implements F1.14 (hex mode), F1.15 (viewer encodings), F1.16 (viewer search), F1.17 (editor search and replace),
F1.18 (editor encodings and EOL), F1.19 (editor syntax highlighting), F2.17's viewer syntax part (pulled forward),
F1.3 (quick view) and the viewer tab width (scope §4).

**Tasks:**
- Hex mode, `F4` in the viewer: offset column, 16 bytes in hex, ASCII gutter, on the same windowed reads
  (`viewer/buffer.py`), any file size; switching modes keeps the top byte visible.
- Tab width: `[viewer] tab_width`, default 8.
- Encodings (new dependency `charset-normalizer`), shared by viewer and editor: a BOM wins, otherwise detection on
  a head sample; `Shift+F8` opens the encoding menu (UTF-8, UTF-16LE/BE, cp1251, koi8-u, latin-1 and the full
  searchable codec list); `F8` in the viewer cycles a short ring (`[viewer] encodings`); re-decoding renders only
  the visible window; the status bar shows the encoding. A manual choice is remembered for the file for the
  session.
- Viewer search, `F7`: text (case toggle), regex, hex bytes (`4D 5A`), direction; `Shift+F7` / `Alt+F7` next and
  previous; the scan runs as a worker over the whole file with progress and cancel; hits are highlighted; wrap-around
  is announced; a regex gets a scan budget per window and a warning instead of a hang.
- Editor search and replace: `F7` find (text or regex, case, whole word), `Shift+F7` next, `Ctrl+F7` replace with
  Replace / All / Skip / Cancel; regex groups in the replacement (`\1`); "All" reports the count and is one undo
  step.
- Editor encodings and EOL: open uses the shared detection; `Shift+F8` re-decodes from disk (asks first when the
  buffer is modified); save-as gains encoding and EOL (LF/CRLF) selectors; the status bar shows both.
- Syntax highlighting (new dependency `pygments`) in the viewer and the editor: lexer by extension, shebang or
  modeline; token colours from the theme; the editor re-lexes the edited region (or a debounced window) so typing
  stays fast; off above 5 MB or for lines over 50,000 characters, with a status-bar indicator and a toggle.
- Quick view, `Ctrl+Q`: the passive panel previews the active panel's cursor item — the head of a text file
  (first 64 KB, viewer engine), entry count and total size of a directory (computed by a cancellable worker), an
  info card for a binary (size, type guess, mtime, permissions); updates 150 ms after the cursor rests; `Ctrl+Q`
  again restores the file panel. Textual's built-in `Ctrl+Q` quit binding is removed.

**DoD:**
- A Windows-1251 file is detected, shown readable, edited and saved byte-identical where untouched.
- Hex offsets and bytes match `xxd` on a fixture; a hex search finds a byte pattern in a large binary with
  progress and a working cancel.
- Regex replace `(\d+)-(\d+)` → `\2-\1` works; Replace All on a 100,000-line file undoes in one step.
- Changing EOL to CRLF on save converts every line ending exactly once.
- Python, JavaScript, Markdown and TOML fixtures highlight as their snapshots.
- Moving the cursor quickly across 50 files with quick view on never blocks navigation; directory totals stream in
  and cancel when the cursor moves on; a binary shows the info card.
- (Manual, owner) A 1 GB log opens instantly in hex mode and `End` is instant; typing in a 5,000-line Python file
  with highlighting on feels no slower than with it off.

**Tests:** unit — hex row formatting, mode-switch position math, detection golden set (UTF-8, UTF-8 with BOM,
UTF-16LE, cp1251, koi8-u; at least 95 % correct), invalid bytes keeping offsets right, text/regex/hex scanners and
the regex budget, replace with groups, EOL conversion on save, lexer selection and the size threshold; integration
(Pilot) — `F4`/`F7`/`Shift+F8` flows in the viewer, find/replace flows in the editor, the modified-buffer re-decode
prompt, quick view following the cursor with a fake clock; lint green.

### v1.10 — v1.9 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.9 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.9 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.9-validation.md](roadmap/implementation/v1.9-validation.md) and every problem noted in a Comments line of
[v1.9-human-review.md](roadmap/implementation/v1.9-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.10.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.11 — Find file and content search

**Status:** ⏳ planned.

**Goal:** `Alt+F7` answers "where is it?", by name and by content, without freezing the UI.

Implements F1.21 (find file).

**Tasks:**
- The find dialog, `Alt+F7` in panel context: masks (v1.1 engine), the root (active directory or a typed path),
  subdirectories with an optional depth, optional content search (plain or regex, case toggle, encoding-aware
  through the v1.9 detection), size and date quick filters; every input has history (v1.7); the last query is
  restored on the next `Alt+F7`.
- `mycom/fs/search.py`: content search delegates to `rg` (`--json`) when it is on `PATH` and the options map to its
  flags; otherwise an internal scanner in a worker; both return the same match set.
- Results stream into the dialog's list as they are found (`path:line  text`), with progress (directories scanned,
  matches) and a Cancel that stops the scan within 200 ms. `Enter` on a result moves the active panel to the file
  and puts the cursor on it; `F3`/`F4` view or edit it in place; `Ctrl+Enter` continues a stopped search. The list
  stays a dialog in v1 (the temp panel is v3+).

**DoD:**
- A name search over 100,000 files streams results and finishes without freezing the UI.
- A content regex finds fixture strings inside cp1251 files.
- The `rg` backend and the internal scanner return the same matches on the fixture corpus.
- `Enter` on a result lands the panel cursor on that file; Cancel stops within 200 ms.
- (Manual, owner) On a real source tree (this repository plus a large `node_modules`) a content search stays
  responsive and Cancel is immediate.

**Tests:** unit — the `rg` argument builder and JSON parser, the internal scanner (encodings, regex, binary skip),
the equivalence of both backends on a fixture corpus, size/date filters; integration (Pilot) — search, stream,
cancel, jump, `F3` from a result, the restored last query; lint green.

### v1.12 — v1.11 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.11 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.11 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.11-validation.md](roadmap/implementation/v1.11-validation.md) and every problem noted in a Comments line of
[v1.11-human-review.md](roadmap/implementation/v1.11-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.12.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.13 — Archives

**Status:** ⏳ planned.

**Goal:** archives behave like directories: browse in, view, copy out, and create new ones without leaving the
panels.

Implements F1.28 (archive browsing) and F1.29 (create and extract), and completes F1.13's `.zip` → archive rule.

**Tasks:**
- A panel provider seam: a panel lists `FileEntry` snapshots from a provider — `LocalProvider` (today's code) or
  `ArchiveProvider`. The seam change updates ARCHITECTURE §Panels and gets a contract test.
- `mycom/fs/archive.py`: zip, tar, tar.gz/tgz, tar.bz2 and tar.xz through the standard library; 7z through
  `py7zr` as an optional extra (`mycom[7z]`), and a clear message when it is missing. The central directory is read
  once; subdirectories open instantly; `..` at the archive root returns to the real directory.
- `Enter` on an archive enters it (the shipped association rule); `F3`/`F4` (read-only) extract the member to a
  temp cache that is removed on exit; one level of nested archive works through temp extraction.
- `F5` inside an archive extracts the selection to the passive panel through the operation engine (progress,
  conflicts, recovery). Member paths that would escape the target (`../`, absolute paths, zip-slip) are refused.
- Encrypted archives ask for the password, cached for the session per archive, never written to the DB or logs; a
  wrong password asks again; Cancel leaves the archive cleanly.
- Create, `Shift+F1` on a selection: format (zip, tar.gz, tar.xz, 7z with the extra), name (defaulted from the
  directory or the selection), compression level, "delete files after" (off by default); progress in entries and
  bytes; Cancel removes the partial archive.
- Extract, `Shift+F2` on an archive under the cursor: target (default the passive panel), "with full paths".
- A corrupt archive shows an error dialog and the panel stays on the real directory.

**DoD:**
- Every listed format browses and extracts a fixture byte-identical, with mtimes restored where the format keeps
  them.
- A 10,000-member zip lists in under a second; a member opens in the viewer.
- Create a zip from a 500-file selection, extract it elsewhere: the tree diff is clean, unicode names and spaces
  included; Cancel mid-create leaves no partial file.
- A zip-slip fixture is refused; a corrupt archive shows the error and nothing changes.
- The temp cache is gone after exit.
- (Manual, owner) Compressing 1 GB keeps the UI responsive with live progress; a password-protected zip opens
  after the password and asks again after a wrong one.

**Tests:** unit — listing mapping for each format, path safety (zip-slip, absolute, `..`), password caching rules
(never persisted), the temp-cache lifecycle, the provider contract; integration — browse/view/extract/create
round-trips on fixtures, conflict during extraction, cancelled creation, `Enter` on `.zip`; 7z tests skip without
the extra; lint green.

### v1.14 — v1.13 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.13 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.13 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.13-validation.md](roadmap/implementation/v1.13-validation.md) and every problem noted in a Comments line of
[v1.13-human-review.md](roadmap/implementation/v1.13-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.14.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.15 — Menus, themes, help

**Status:** ⏳ planned.

**Goal:** every feature is discoverable from the F9 menus, and the look is a choice: three themes, user themes,
live switching.

Implements F1.24 (menu bar), F1.23 (theming) and the keymap-reference part of F2.15 (help).

**Tasks:**
- The F9 menu bar — **Left / Files / Commands / Options / Right**, the FAR layout — on the dialog kit, generated
  from the keymap registry: each `Command` gains its menu placement (menu, group, order), and the menu shows its
  live shortcut. Left/Right hold view mode, sort, re-read and the locations menu for that panel. Arrows, hotkey
  letters, `Enter` and `Esc` navigate; the mouse works. Invoking an item runs the same action as its key.
- Themes as TOML files: `mycom/themes/far-classic.toml` (the current palette, moved out of `theme.py`),
  `dark-modern.toml` and `light.toml`, plus user themes in `~/.config/mycom/themes/`, each with a `base` it
  inherits from. Keys cover panels, dialogs, menus, viewer and editor, highlighting groups (v1.1) and syntax tokens
  (v1.9); every key has a 256-colour fallback.
- Theme picker at `F9 → Options → Theme`: applies live, without restart; the choice is kept in the state DB
  (`config.toml` stays user-authored).
- Help, `F1`: a generated keymap reference per context (panel, viewer, editor, dialog) from the registry; the full
  help system is v3+.
- Audits: no hard-coded colour left in widget code (a test greps for colour literals outside the themes) and no
  user-facing action missing from the menus.

**DoD:**
- Every P0/P1 action shipped so far appears exactly once in the menus with its live shortcut; changing a binding
  in `[keybindings]` changes the menu label.
- Switching themes recolours everything live with no restart and no leftover colours.
- A user theme overriding two keys inherits the rest from its base.
- `F1` shows the reference for the current context.
- (Manual, owner) All three themes read well on a 256-colour terminal (`TERM=xterm-256color`, tmux) and on
  truecolor iTerm2.

**Tests:** unit — menu generation from the registry (an action without a placement fails the test), theme parsing,
inheritance and fallback, a contrast check of each theme's 256-colour fallback pairs, the colour-literal audit;
integration (Pilot) — F9 traversal with arrows and hotkeys, invoking an item equals pressing its key, live theme
switch, `F1` per context; lint green.

### v1.16 — v1.15 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v1.15 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v1.15 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v1.15-validation.md](roadmap/implementation/v1.15-validation.md) and every problem noted in a Comments line of
[v1.15-human-review.md](roadmap/implementation/v1.15-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.16.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v1.17 — Public release

**Status:** ⏳ planned.

**Goal:** package and publish the complete orthodox file manager — the first public release.

Release engineering, formerly the last task of the agent-embedding phase, is its own phase since the AI layer moved
to v2: the first public release ships the complete file manager, and v2 phases ship as updates to the published
package. Implements the Phase 1 exit gate of the PHASE1 spec without its AI items, which move to v2, and the full
criteria of F1.27 (logging) except AI redaction.

**Tasks:**
- Packaging: `pyproject.toml` metadata for PyPI (classifiers, URLs, readme, the `mycom` entry point, the `7z`
  extra); `uv build` produces a wheel and an sdist that install and start in a clean virtualenv; the install path
  `uv tool install mycom` and `pipx install mycom`; a Homebrew formula in a tap repository.
- Logging, F1.27 in full (`mycom/logging_setup.py`): a rotating file in the state directory capped at 10 MB in
  total, subsystem loggers (`fs.ops`, `ui`, `console`, `archive`), `MYCOM_LOG_LEVEL` / `MYCOM_LOG_FILE` and a
  `--log-level` command-line flag, and a crash handler that writes a traceback report file and shows a dialog
  pointing to it instead of a raw traceback over the TUI. A redaction filter for secrets is in place; its AI part
  (prompts, API keys) is verified in v2.1.
- Exit gate: the full suite green with no P0 regression; a clean run with no network; at least three external
  testers do the daily-driver workflow and their findings are fixed or recorded with a home.
- Release notes, including the F1.7 change (`F8` now moves to the trash) and the Windows limitations; README and
  the docs site refreshed (`mkdocs build --strict`) → **first public release**.

**DoD:**
- The built wheel installs into a clean virtualenv and starts headless; `mycom --log-level debug` writes a readable
  trace of a copy operation; a forced crash produces the report file and the dialog; the log never exceeds its cap.
- (Manual, owner) `uv tool install mycom` and `pipx install mycom` work on a clean macOS and a clean Linux machine;
  the Homebrew formula installs and runs.
- (Manual, owner) The upload to PyPI and the tap update are done by the owner.
- (Manual, owner) Three external testers complete the workflow; the exit-gate checklist in
  [feature-coverage.md](feature-coverage.md) (Part 2, v1.17) is complete.

**Tests:** unit — log rotation and the size cap, subsystem logger names, the `--log-level` flag, the crash-report
writer, the redaction filter on fixture records; integration — install the built wheel into a clean virtualenv and
start the app through Pilot; lint green.

### v1.18 — v1 validation (reserved)

**Status:** 🔒 reserved — opens when v1.17 has been validated; see the [validation log](validation-log.md).

**Goal:** the end-of-version gate. Fix what the validation of v1.17 found, then run the agent validation and the
human review across **the whole of v1** — every phase's cases again, on one build — and fix what fails.

**Tasks:** decided by the validation results: every `FAIL` and every problem noted in a Comments line becomes an
issue; a version-wide `v1-validation.md` / `v1-human-review.md` pair collects the cases of all v1 phases. Nothing
new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `1.18.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

---

## v2 — The AI layer: command palette, Claude Code, context-aware assistant, agent host

The two modules that make MyCom more than a FAR heir, built on the complete file manager: natural language → shell
command (palette), the coding agent one keystroke away, then a context-aware assistant (chat sidebar,
explain/summarize, smart selection, cost guardrails) and a real agent host (headless runner → Agent SDK embedding
with TUI permission prompts). Scope: the AI features of Phase 0 (F0.17–F0.19) and Phase 1 (F1.30–F1.37). Depends
on: v0; v1 for the F9 menus (v1.15), the FS watchers (v1.3), the clipboard (v1.3), the masks engine (v1.1) and the
logging redaction filter (v1.17). Moved here from v0/v1 by decision on 2026-12-11: v2.1 was v0.7, v2.2 was v0.8,
v2.3 was v1.9, v2.4 was v1.10 (its release-engineering task is now v1.9). Renumbered again on 2026-12-12
(odd phases develop, even phases fix): v2.2–v2.4 are now v2.3, v2.5, v2.7, and the public release is v1.17.

**Success criterion:** with an API key and Claude Code installed, the owner does a day of work where the palette
writes the shell commands, the chat answers questions about the open directory and an embedded agent session
makes an approved change — and with no key, no `claude` and no network the same build behaves exactly like v1
(the Phase 1 exit gate's AI item).

**Out of scope for v2:**
- The AI maturity set (v3+): AI rename, editor AI actions, semantic search, the live diff review pane, the agent
  session manager, background agent tasks with notifications.
- Any AI call the user did not start: no background indexing, no telemetry, no network traffic from a non-AI
  session.
- Executing a generated command or an agent tool call without an explicit user action.

### v2.1 — AI foundation: provider config + command palette

**Status:** ⏳ planned.

**Goal:** natural language becomes a shell command, never executed without explicit consent, on an AI layer the
whole product can trust.

Implements F0.17 (provider config and offline degradation), F0.18 (AI command palette) and the AI redaction part of
F1.27.

**Tasks:**
- `mycom/ai/client.py`: the `LLMClient` protocol (`stream(...)` yielding text deltas and a final structured result,
  `count_tokens(...)`) and `AnthropicClient`, the only module that imports `anthropic`, imported lazily on first
  use. Streaming, adaptive thinking, the model from `[llm] model` — its pre-pivot default `claude-sonnet-4-6` is
  replaced by the current Opus (`claude-opus-5-5` as of 2026-12). A `FakeLLMClient` for tests.
- Credentials (`mycom/ai/credentials.py`, `mycom/platform/keychain.py` with the `keyring` package): the env var
  named by `[llm] api_key_env`, otherwise the OS keychain entry; never plaintext config. "AI: set API key" (`F9 →
  Options`) stores it in the keychain; the next AI call uses it without restart.
- Offline rule by design: no AI object exists before the first AI invocation; an unconfigured entry point shows a
  one-time setup dialog; an invalid key shows a friendly authentication dialog with the fix.
- The palette, `Ctrl+Space`, on the dialog kit: an intent input; the context builder sends OS, shell, the active
  directory, the selected *names* and a truncated listing (`[llm] max_context_files`), never file contents; the
  response streams in and ends as structured output `{command, explanation, danger}` (`output_config.format`);
  `Esc` cancels mid-stream.
- `mycom/ai/danger.py`: a local classifier for recursive delete, `chmod -R`, `dd`, `mkfs`, `sudo`, redirection onto
  devices and pipe-to-shell; it can raise the model's danger level, never lower it. A dangerous command is shown in
  red and needs an extra confirmation before Run is possible.
- Actions: Run (through the console pipeline of v0.5), Edit (into the command line), Copy (v1.3 clipboard), Cancel;
  nothing runs without Run; API errors (network, rate limit, refusal) show inline and the palette stays usable.
- Logging redaction verified for AI: prompts are not logged unless `[llm] log_prompts = true`, and API keys never
  appear at any level.
- Menu entries (`F9 → Commands`) and keys through the registry.

**DoD:**
- With no key, every non-AI feature works and invoking the palette shows the setup dialog, not a traceback; after a
  full non-AI session `anthropic` has not been imported.
- Nothing executes without an explicit Run; `Esc` at any point runs nothing; "delete everything here" shows the red
  warning before Run is possible.
- Selected names with spaces and quotes appear correctly quoted in generated commands.
- Offline, the palette shows an inline error within the timeout and the app stays usable.
- (Manual, owner) The 10-case golden set (list, find, archive, rename, git) against the real API produces commands
  that run correctly in the panel's directory; first tokens appear within 2 s.
- (Manual, owner) `tcpdump` during a non-AI session shows no outbound connection from the app; a key set through
  the keychain works without restart.

**Tests:** unit — the danger classifier, the context builder (quoting, spaces, truncation), structured-output
parsing and validation, credentials resolution order with a fake keychain, the redaction filter on AI records, the
lazy import; integration (Pilot) — the palette flow against `FakeLLMClient` with streamed chunks and a fake clock
(Run, Edit, Copy, Cancel, `Esc` mid-stream, inline errors, the setup dialog); zero paid calls; lint green.

### v2.2 — v2.1 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v2.1 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v2.1 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v2.1-validation.md](roadmap/implementation/v2.1-validation.md) and every problem noted in a Comments line of
[v2.1-human-review.md](roadmap/implementation/v2.1-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `2.2.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v2.3 — Open Claude Code here

**Status:** ⏳ planned.

**Goal:** the coding agent one keystroke away from any directory, with the panels showing its changes when it
exits.

Implements F0.19. The cheapest Claude Code integration with immediate value: suspend the TUI, hand the terminal to
`claude` in the active panel's directory, resume and refresh when it exits.

**Tasks:**
- Chord keys in the keymap registry (`ctrl+k c`, later `ctrl+k t` and `ctrl+k a`): the key bar shows the pending
  prefix; the registry change updates ARCHITECTURE §Keymap and its contract test.
- `mycom/claude_code/launcher.py`: `Ctrl+K C` and `F9 → Commands → Claude Code here` launch `claude` in the active
  panel's directory through `App.suspend()` (the same mechanism as the command line): full colours, resize, and
  `Ctrl+C` belong to `claude`. On exit the TUI resumes and both panels refresh.
- Binary discovery on `PATH` (`shutil.which`); when it is missing, a dialog explains how to install Claude Code with
  the documentation link — no crash and no dead menu item.
- `[claude_code] launch = "inline" | "external"`: external opens a new terminal window instead (macOS Terminal or
  iTerm, `$TERMINAL` on Linux); the panels refresh through the v1.3 watchers.
- Release notes and README: every Phase 0 feature (F0.1–F0.19) is now shipped.

**DoD:**
- A fake `claude` that creates a file: after it exits, the file is in the panel without a manual refresh.
- Without `claude` on `PATH`, the install dialog appears and the app state is unchanged.
- (Manual, owner) A real `claude` session starts in the active panel's directory (`pwd` inside it), works fully
  interactively with colours, resize and `Ctrl+C`, and on exit the panels show its changes — under tmux and in a
  plain terminal, on macOS and on Linux.
- (Manual, owner) The external-terminal option opens Terminal/iTerm on macOS and `$TERMINAL` on Linux.

**Tests:** unit — chord resolution in the registry, binary discovery, launch-command construction (inline and
external, per platform); integration — a fake `claude` script round-trip through the suspend path, the
missing-binary dialog, the menu entry; lint green.

### v2.4 — v2.3 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v2.3 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v2.3 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v2.3-validation.md](roadmap/implementation/v2.3-validation.md) and every problem noted in a Comments line of
[v2.3-human-review.md](roadmap/implementation/v2.3-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `2.4.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v2.5 — AI II: chat sidebar, explain/summarize, smart selection, guardrails

**Status:** ⏳ planned.

**Goal:** the assistant sees what you see, and it cannot run up a bill unnoticed.

Implements F1.30 (cost guardrails), F1.31 (explain/summarize), F1.32 (smart selection), F1.33 (chat sidebar) and the
usage-display part of F0.17. The guardrails come first: every AI feature, the v2.1 palette included, goes through
them.

**Tasks:**
- `mycom/ai/gateway.py`: the one entry point for every AI call. It counts input, output and cache tokens from the
  API's `usage` fields, prices them from a pricing table kept as data, and stores per-session and per-day totals in
  a new `ai_usage` table (state DB migration). Every AI surface shows a footer (`session: 41k tok · ~$0.31`). A soft
  daily budget warns; a hard daily budget blocks the next request with an override dialog (the override is
  logged). A payload estimated over 20,000 tokens gets a `count_tokens` preflight and a confirmation. The palette
  moves onto the gateway.
- The chat sidebar, `Alt+A`: a right-hand pane (the panels narrow) with a streamed Markdown conversation. Context
  chips toggled per message: the active directory listing (truncated), the selected names, the file open in the
  viewer or editor (content within a size cap). `/clear`, `/context` (shows exactly what would be sent), `/model`;
  the stable context prefix is prompt-cached; `Esc` interrupts a stream and keeps the partial answer; "save
  transcript" writes a Markdown file. Shell commands the chat proposes get the palette's Run / Edit / Copy and
  danger rules; Run is always explicit.
- Explain/summarize, `Alt+F3` on the cursor item and from the viewer: a file gets "what it does and how it is
  built" (code) or a summary (documents); a directory gets an overview from names, sizes and the head of its README.
  Text beyond the size cap is sampled from head and tail, and the output says so. A binary file shows the info card
  and makes no API call. The result pane offers Copy, "Ask follow-up" (opens the sidebar with the same context) and
  Close.
- Smart selection: an AI mode in the `Gray +` dialog turns a criterion ("logs older than a week, but not gzipped")
  into a structured predicate — masks (v1.1) plus size, date and attribute ranges — shown in plain words and
  editable before it is applied; the predicate runs locally through the v0.3 selection model. File names leave the
  machine only when the predicate cannot be derived without examples, and the dialog says so. Zero matches report
  "nothing selected"; offline, the dialog works in mask mode.

**DoD:**
- The usage counters match the API-reported `usage` across streaming and non-streaming calls in recorded fixtures;
  the hard budget blocks with the override dialog; the preflight fires for an oversized context and Cancel sends
  nothing; per-day counters reset at the date change.
- `/context` shows exactly the payload, and a disabled chip is absent from the request.
- A command proposed in the chat never runs without Run, and is flagged like in the palette.
- The smart-selection golden set (10 criteria) produces predicates equal to a hand-written oracle on a fixture
  tree, and the predicate is shown before applying.
- Explain on a 500 MB log sends only the disclosed sample; on a binary it makes no call.
- (Manual, owner) With the real API, "select all logs older than a week" selects exactly those files after the
  preview; summarize on a directory starts streaming within 2 s; the second chat message with unchanged context
  reports `cache_read_input_tokens > 0`; the sidebar reflows at 80 and 200 columns.

**Tests:** unit — usage accounting and pricing, budget states and the day rollover with a fake clock, the preflight
threshold, the predicate schema validation and compilation, context assembly caps and chip filtering, head/tail
sampling; integration (Pilot) — sidebar, explain and smart-selection flows against a fake streaming client,
interruption with `Esc`, the budget dialogs; zero paid calls; lint green.

### v2.6 — v2.5 validation fixes (reserved)

**Status:** 🔒 reserved — opens when v2.5 has been validated; see the [validation log](validation-log.md).

**Goal:** fix what the agent validation and the human review of v2.5 found, before the next
development phase builds on it.

**Tasks:** decided by the validation results: every `FAIL` in the Results table of
[v2.5-validation.md](roadmap/implementation/v2.5-validation.md) and every problem noted in a Comments line of
[v2.5-human-review.md](roadmap/implementation/v2.5-human-review.md) becomes an issue. Nothing new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `2.6.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

### v2.7 — Claude Code II: headless runner and Agent SDK embedding

**Status:** ⏳ planned.

**Goal:** the agent becomes a first-class part of the file manager: tasks run in a pane, sessions live inside the
app, and every tool call it makes waits for the user's approval.

Implements F1.34 (headless runner), F1.35 (Agent SDK session), F1.36 (context passing) and F1.37 (permission
prompts as TUI dialogs). This phase completes the AI layer.

**Tasks:**
- `mycom/claude_code/runner.py`: `Ctrl+K T` asks for a one-shot task and runs `claude -p "<task>" --output-format
  stream-json --verbose` in the active directory, in its own process group. A transcript pane renders assistant
  text, tool calls as one-liners (`⚒ Edit src/app.py`) and the result; the panels refresh through the v1.3 watchers.
  The task is foreground-modal and cancellable (`Esc` → confirm → the process group is terminated, no orphans
  within 2 s). A summary line shows exit status, files touched, duration and cost when reported. A missing or
  logged-out `claude` gets a guided dialog. The transcript stays viewable until the next task.
- `mycom/claude_code/session.py` (`claude-agent-sdk` as the optional extra `mycom[agent]`): `Ctrl+K A` opens a
  multi-turn session in the active directory through `ClaudeSDKClient`, with the working directory, allowed tools
  and permission mode from `[claude_code]`. A conversation pane streams assistant text and tool activity; `Esc`
  interrupts the current turn without ending the session; closing the pane ends it. Transcripts are saved to a new
  `agent_sessions` table and can be reopened read-only. Without the extra, the menu entry is hidden and the key
  shows an install dialog.
- Context passing: a strip above the prompt shows what will be attached — the selected paths, the active and
  passive directories, optionally the file open in the viewer or editor — each item toggleable; `@` autocompletes
  entries from both panels (quoted, panel-relative or absolute); a "show prompt" toggle shows the composed prompt.
  The app passes paths, never file contents; the agent reads files with its own tools.
- Permission prompts: the SDK's `can_use_tool` callback raises a dialog-kit modal while the turn waits: the tool,
  its concrete input (a diff preview for Edit and Write, the command line for Bash), and **Allow once · Allow
  <tool> for this session · Deny** with an optional message passed back to the agent. Presets in `[claude_code]
  permissions`: "ask for everything", "ask for writes and bash" (default), "auto-accept edits" — mapped to the
  SDK's permission modes. Every decision is logged with the tool and a redacted summary.
- Release notes, README and docs: the AI layer is complete (F1.30–F1.37 shipped); the Phase 1 exit gate's AI item
  is verified — a clean run with no API key, no `claude` and no network.

**DoD:**
- Against a mock transport, an Edit request shows its diff before Allow; Deny with a message reaches the agent;
  "Allow for session" stops further prompts for that tool until the session ends; a request arriving mid-stream
  pauses the turn and resumes after the decision.
- With three selected files, the composed prompt contains exactly those three paths; switching one off removes it.
- Cancelling a runner task leaves no process from its group after 2 s.
- With no API key, no `claude` binary and no network, the app behaves like v1 and every AI entry point shows its
  setup or install dialog.
- (Manual, owner) "Create a README describing this directory" as a headless task streams live and the README
  appears in the panel without a refresh.
- (Manual, owner) An embedded session takes a task and a follow-up correction in the same context, edits files only
  after approval, and the panels refresh live — on macOS and on Linux.

**Tests:** unit — the stream-json parser (text, tool use, result, errors), process-group cancellation with a fake
`claude`, the permission-callback bridge (allow once, allow for session, deny with message), preset mapping to
permission modes, context composition and `@` completion, transcript persistence; integration — a scripted SDK
session over a mock transport exercising the full approve/deny matrix, the runner pane with a fake binary; zero
paid calls; lint green.

### v2.8 — v2 validation (reserved)

**Status:** 🔒 reserved — opens when v2.7 has been validated; see the [validation log](validation-log.md).

**Goal:** the end-of-version gate. Fix what the validation of v2.7 found, then run the agent validation and the
human review across **the whole of v2** — every phase's cases again, on one build — and fix what fails.

**Tasks:** decided by the validation results: every `FAIL` and every problem noted in a Comments line becomes an
issue; a version-wide `v2-validation.md` / `v2-human-review.md` pair collects the cases of all v2 phases. Nothing
new is built here.

**DoD:** every failed case passes when the validation harness re-runs it; every fix has a regression test; the
validation log records the re-run. Released as `2.8.0`; this phase's own validation docs cover the fixes.

**Tests:** a regression test per fix; the failed validation cases re-run through the UI.

---

## Future (v3+, not scheduled)

Held in [far-spec/PYTHON_TUI_PHASE2_SPEC.md](far-spec/PYTHON_TUI_PHASE2_SPEC.md) with full acceptance criteria,
deliberately out of this roadmap: panel filters, extended sorting, custom columns, tree/info panels, window stack
(F12), settings UI, keybinding editor, folder/file compare, temp panel, SFTP panel, background operation queue,
plugin API — and the AI maturity set: AI rename, editor AI actions, semantic search, the diff review pane, and the
agent session manager. Opportunistic ideas (sort groups, xlat, process panel, Python user-snippets, localization
beyond en/uk, an MCP server exposing panel state) live in the product scope §13.
