---
name: execute-issues-local
description: Local copy of /execute-issues - implement a phase's issues from the local tracker file in dependency order (implement, validate, one local commit per issue, mark closed in the tracker), then write the execution report. No gh, no push.
---

# Skill: Execute Issues Locally

Execute the issues of one phase sequentially: implement, validate, commit, mark the issue closed
in the local tracker, and generate a report. Same discipline as `/execute-issues`, but the issue
list is the tracker file on disk (`spec/roadmap/implementation/v{A.B}-tracker.md`, created by
`/track-issues-local`) and nothing goes to GitHub: no `gh`, no `git push`.

## Usage

```
/execute-issues-local <phase> [--issue MC-xxx] [--dry-run]
```

- `/execute-issues-local v1.1` -- execute all open issues of phase v1.1
- `/execute-issues-local v1.1 --issue MC-047` -- execute a single issue
- `/execute-issues-local v1.1 --dry-run` -- show the execution plan without changes

**One phase per run** (roadmap versioning model): execute the issues of ONE phase, then stop.

## Instructions

### Step 0: Verify prerequisites

1. Confirm we are on the expected branch (e.g. `main`, the user's working branch, or the cloud
   session's branch).
2. Confirm the working tree is clean (`git status`).
3. Normalize the phase to `vA.B`.
4. Read the tracker `spec/roadmap/implementation/v{A.B}-tracker.md`. If it does not exist, stop and
   tell the user to run `/track-issues-local @spec/roadmap/implementation/v{A.B}-issues.md` first.
5. Read the phase issues file for the detailed descriptions:
   `spec/roadmap/implementation/v{A.B}-issues.md`.
6. Read [spec/roadmap.md](../../../spec/roadmap.md) for the phase Goal/Tasks/DoD (and the far-spec
   F-item acceptance criteria it references), [spec/architecture.md](../../../spec/architecture.md)
   for the components and invariants the issue must honor, and
   [spec/mission.md](../../../spec/mission.md) §Principles + §Non-goals (binding). `CLAUDE.md` (if
   present) has the code conventions.

### Step 1: Build the execution queue

From the tracker's Issues table, build an ordered queue based on dependencies:
- Take every issue whose Status is not `closed` (`open`, and `failed` ones for a retry).
- Order by the `Depends on` column; issues with no unmet dependencies go first. A dependency is met
  only when its row is `closed`.
- If `--issue MC-xxx` is given, execute only that issue (but verify its dependencies are `closed`).

Show the user the execution plan. With `--dry-run`, stop here.

### Step 2: Execute each issue (loop)

For each issue in the queue:

#### 2a. Announce

Print: `--- Starting MC-xxx: {title} ---`

#### 2b. Read issue details

Read the full issue description from the issues file (the detailed section for this MC-xxx).

#### 2c. Implement

Execute the tasks described in the issue. Follow the conventions in `CLAUDE.md` and the principles
in `spec/mission.md`. Route by component and honor its invariants
([spec/architecture.md](../../../spec/architecture.md)):

- **Panels / fs** (`mycom/panels/`, `mycom/fs/`): panels consume immutable `FileEntry` snapshots
  and never touch the disk directly; sorting stays a pure function; selection invariants (`..`
  unselectable, selection-else-cursor, deselect-on-success) hold.
- **File operations** (`mycom/fileops/`): plan → execute with injected policies; **no data loss**
  (source untouched until the operation completes; cancel safe at chunk boundaries); cross-device
  move = copy + verified delete.
- **Console** (`mycom/console/`): PTY passthrough (`script(1)` model); `cd` intercepted, never
  spawned; bounded ring buffer; cd-sync is an invariant.
- **Viewer / editor** (`mycom/viewer/`, `mycom/editor/`): windowed reads — never load a file whole;
  EOL and trailing-newline preservation; guards (dirty-close, external-change) always prompt.
- **Widgets / keymap / theme** (`mycom/widgets/`, `keymap.py`, `theme.py`): every modal is built on
  the dialog kit (zero ad-hoc modal code); no hard-coded keys or colors — keymap registry and theme
  files only.
- **AI** (`mycom/ai/`): everything goes through the `LLMClient` seam — the core never imports the
  Anthropic SDK directly; offline degradation (no AI object before first invocation);
  confirm-before-run for generated commands; structured outputs for programmatic results.
- **Claude Code** (`mycom/claude_code/`): binary discovery on PATH with a graceful missing-binary
  dialog; suspend/attach owns nothing of the child's terminal semantics; agent tool-use goes
  through TUI permission dialogs.
- **Platform** (`mycom/platform/`): the only place OS-conditional code lives.
- **Single-writer rule (global):** workers never touch widgets; anything > 100 ms runs async with
  visible progress.
- **Contract changes:** any change to a stable seam (FileEntry shape, selection invariants,
  plan/policy seams, keymap registry, theme format, `LLMClient`, state-DB schema) updates
  `spec/architecture.md` **AND** its contract test, in the same commit.
- Follow existing style/patterns; keep each phase self-contained (don't pull later phases' scope in
  early — mission Non-goals are binding).

#### 2d. Validate

1. **Tests:** `uv run pytest` (unit + contract tests pinning the seams + Pilot-driven integration
   tests — keyboard flows, not direct method calls).
2. **Lint:** `uv run ruff check {changed paths}` (and `uv run ruff format --check` if configured).
3. **Syntax/import:** `uv run python -m py_compile {changed_py_files}` and an import check for
   changed modules.
4. **Contract consistency:** the touched seams match `spec/architecture.md` and their contract tests.
5. **Acceptance criteria:** go through each criterion from the issue and verify against the phase
   DoD in `spec/roadmap.md` (and the referenced far-spec F-items).

Run every tool through uv, from the project's environment: `uv run pytest`, `uv run ruff check`,
`uv run --group docs mkdocs build --strict`. A bare `pytest` may be a global one without the
project's dependencies (a cloud VM has one). In a cloud session the SessionStart hook
(`.claude/hooks/cloud-setup.sh`) has already run `uv sync --all-groups`. The full suite takes
about 2.5 minutes, longer than the default 2-minute command timeout of a cloud session: run it
with a 10-minute Bash timeout (600000 ms).

Record pass/fail for each check. **Tests are part of the work.** No paid or networked calls in
validation/CI: mock the `LLMClient` seam, fake the `claude` binary; filesystem behavior runs on
tmpfs fixtures, not mocks.

#### 2e. Mark the issue closed in the tracker

In `v{A.B}-tracker.md`: set the issue's Status to `closed` and Closed to today's date (leave
Commit as `—`; the hash does not exist yet). Append a Log entry — this replaces the GitHub
close comment:

```markdown
### MC-xxx — closed {YYYY-MM-DD}

**Files changed:** {count}

What was done:
- {key change}

Validation: [x] pytest · [x] ruff · [x] contracts · [x] acceptance

Acceptance criteria:
- [x] {criterion}
```

#### 2f. Commit (local only)

One commit per issue: the implementation files plus the tracker update.

```bash
git add {specific files created/modified} spec/roadmap/implementation/v{A.B}-tracker.md
git commit -m "$(cat <<'EOF'
MC-xxx: {title}

{1-2 sentence summary of what was implemented}

Tracker: spec/roadmap/implementation/v{A.B}-tracker.md

{Co-Authored-By trailer for the current session}
EOF
)"
```

Do **not** push.

#### 2g. Log progress

Append to the in-memory execution log: issue ID + title, commit hash, files changed, validation
results, status (success/partial/failed).

### Step 3: Handle failures

If implementation or validation fails for an issue:

1. Do NOT commit broken code.
2. Revert the attempt: `git checkout -- .` for tracked files, and delete the new files this attempt
   created (name them; never run a blanket `git clean`).
3. Then, in the tracker, set the issue's Status to `failed` and append a Log entry
   `### MC-xxx — failed {YYYY-MM-DD}` explaining what failed. This tracker edit is committed with
   the next commit that touches the tracker (the next issue or the execution report).
4. Log the failure.
5. Ask the user: continue to the next issue (if it doesn't depend on this one), or stop?

### Step 3b: Stop at the phase boundary; no auto-release

**When the phase's issues are all done, STOP.** Do not start the next phase. **Do NOT bump the
version automatically** — never change `VERSION`, `RELEASE.txt` or a git tag without explicit user
confirmation; report completion and let the user (or `/ship-phase-local`) release via
`/release-version-local`.

Version notation `A.B.C`: `A` = roadmap version, `B` = phase, `C` = post-release fix. Roadmap
phase `vA.B` → semver `A.B.0`. If some issues failed or were skipped, do NOT release — note in the
report that the phase is incomplete.

### Step 4: Generate the execution report

After all issues are processed (or on stop):

1. Fill the tracker's Commit column: for each `closed` row, the short hash of its commit
   (`git log --format=%h --grep '^MC-xxx:' -n 1`).
2. Write `spec/roadmap/implementation/v{A.B}-execution-report.md`:

```markdown
# Phase v{A.B} -- Execution Report

**Date:** {date}
**Branch:** {branch name}
**Tracker:** [v{A.B}-tracker.md](v{A.B}-tracker.md)
**Target release:** {A.B.0}
**Executed by:** Claude Code (local pipeline, nothing pushed)

## Summary

| Status | Count |
|--------|-------|
| Completed | {n} |
| Failed | {n} |
| Skipped | {n} |
| Remaining | {n} |

## Issues

| # | MC ID | Title | Phase | Status | Commit | Files | Tests |
|---|-------|-------|-------|--------|--------|-------|-------|
| 1 | MC-045 | ... | v1.1 | completed | a1b2c3d | 4 | pass |

## Detailed Results

### MC-045: ...
**Status:** completed · **Commit:** a1b2c3d
**Validation:** [x] pytest · [x] ruff · [x] contracts · [x] acceptance

## Next Steps
{remaining issues + dependencies; or "phase complete — awaiting review and /release-version-local A.B.0"}
```

3. Commit the report and the tracker together (`docs: v{A.B} execution report`, with the
   `Co-Authored-By` trailer). Do not push.

## Important Rules

- **Local only.** No `gh`, no `git push`, nothing created on GitHub. Publishing (`git push`) is the
  user's separate decision.
  Never write `#<number>` in a commit message: once the branch reaches GitHub, `#2` links the
  commit to issue #2 (and `Closes #2` / `Fixes #2` / `Resolves #2` closes it). Refer to MC ids
  and to review findings as `finding N`.
- **One issue at a time.** Never work on multiple issues simultaneously.
- **One phase at a time.** Execute only the given phase's issues; stop at the phase boundary.
- **Dependency order.** Never start an issue whose dependencies are not `closed` in the tracker.
- **Clean commits.** Each issue = one commit (implementation + its tracker update). No mixing work
  across issues.
- **No broken code.** Only commit code that passes validation (pytest + ruff).
- **Tests ship with the feature.** Mock the `LLMClient` seam and the `claude` binary; never call
  paid APIs or the network; drive UI acceptance through Pilot key presses.
- **Scope discipline.** Mission Non-goals are binding: no later-version features early (v3+ stays
  out), no plugin system, AI stays optional (offline degradation), generated commands never
  auto-execute.
- **No data loss.** File operations never leave the source in a broken state; cancellation is
  always safe.
- **Contracts stay stable.** A seam change updates `spec/architecture.md` and its contract test in
  the same commit.
- **Ask on ambiguity.** If an issue description is unclear, ask the user rather than guessing.
- **Progress updates.** Print a short status line after each issue completes.
