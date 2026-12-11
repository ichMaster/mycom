---
name: run-phase-local
description: Local copy of /run-phase - run one roadmap phase through /generate-issues then /track-issues-local then /execute-issues-local, using a tracker file on disk instead of GitHub issues. Nothing is pushed. Stops at the phase boundary; never releases.
---

# Skill: Run Phase Locally (generate → track → execute)

Drive one roadmap **phase** (`vA.B`) through the issue pipeline in a single command, entirely on
the local disk:

1. **`/generate-issues <phase>`** — decompose roadmap §`vA.B` into
   `spec/roadmap/implementation/v{A.B}-issues.md` (the same skill as the GitHub pipeline; it only
   writes the local file).
2. **`/track-issues-local <file>`** — register the issues in
   `spec/roadmap/implementation/v{A.B}-tracker.md` (instead of GitHub issues).
3. **`/execute-issues-local <phase>`** — implement each issue in dependency order (code → pytest +
   ruff → one local commit per issue → mark closed in the tracker), then write
   `v{A.B}-execution-report.md`.

No `gh`, no `git push`. This skill only **orchestrates** the three; it never re-implements their
logic. It **stops at the phase boundary** and does **not** release (that stays a separate
`/release-version-local` step).

## Usage

```
/run-phase-local <phase>
```

- `/run-phase-local 1.1` — run v1.1 through generate → track → execute
- `/run-phase-local v1.2`

`<phase>` is a roadmap phase (`A.B`, with or without the leading `v`). Exactly one phase per run.

## Instructions

### Step 0: Parse and preflight

1. **Normalize** the phase to `vA.B`. Derive the issues file
   `spec/roadmap/implementation/v{A.B}-issues.md` and the tracker
   `spec/roadmap/implementation/v{A.B}-tracker.md`.
2. **Preflight checks** (fail fast — report and stop if any fails):
   - On the expected branch with a **clean working tree** (`git status --porcelain`); if dirty, ask
     before proceeding.
   - Read [spec/roadmap.md](../../../spec/roadmap.md) §`vA.B` — confirm the phase exists and read
     its Goal/Tasks/DoD.
3. **Guard against redoing a finished phase.** The phase is done if any of these holds:
   - a release tag `vA.B.0` exists (`git tag -l`);
   - `RELEASE.txt` has a `Version A.B.0` block (tags may be missing in a cloud session, the file is
     not);
   - the tracker exists and every row is `closed`.
   If so, **stop and ask** whether the user really means this phase. If the tracker exists with
   rows still `open`/`failed`, note it — Stage 2 only adds missing rows and the run resumes at
   Stage 3.

### Step 1: Show the plan

Present the whole pipeline before doing anything mutating: the phase, the issues-file and tracker
paths, and the three stages with their side effects (writes the issues file and the tracker; one
local commit per issue; nothing pushed). Then run straight through — do not re-ask each sub-skill's
own confirmation. Only pause for a genuine fork (Step 3).

### Step 2: Run the three stages in order

Invoke each sub-skill via the Skill tool, in sequence. **Between stages, verify the previous stage
succeeded** (its output artifact exists / its success criterion was met). If a stage fails,
**abort the chain** and jump to Step 4.

1. **Generate** — invoke `generate-issues` with `<phase>`.
   - If `v{A.B}-issues.md` **already exists**: pause and ask whether to **reuse it as-is** or
     **regenerate/overwrite** it.
   - Success criterion: the issues file exists and has an Issues Summary Table with `MC-xxx` rows.
   - `generate-issues` suggests `/upload-issues` as its next step; in this pipeline the next step
     is `/track-issues-local` instead.
2. **Track** — invoke `track-issues-local` with the issues file
   (`@spec/roadmap/implementation/v{A.B}-issues.md`).
   - Success criterion: every `MC-xxx` in the issues file has a row in the tracker.
3. **Execute** — invoke `execute-issues-local` with `v{A.B}`.
   - Success criterion: every tracker row is `closed` and the execution report records pytest green
     + ruff clean.

### Step 3: Stop points (when to break the chain and ask)

- The issues file already exists (Stage 1 — reuse vs regenerate).
- The guard flags the phase as already done (Step 0.3).
- Any stage's validation fails — a failing `pytest`/`ruff`, an issue that can't be implemented.
  **Never** commit broken code to keep the chain moving; abort and report.
- A sub-skill asks a question you can't answer from the phase's spec. Surface it.

### Step 4: Final report

- **Stage 1:** issues file path + issue count + `MC-xxx` id range.
- **Stage 2:** tracker path, rows added.
- **Stage 3:** per-issue commit hashes, pytest/ruff status, execution-report path; or, on abort,
  what completed and what remains.
- **Not pushed:** the commits are local. To publish: `git push`.
- **Next step:** the phase is at its DoD but **unreleased** — suggest
  `/review-and-fix-issues v{A.B}`, then `/release-version-local {A.B}.0`.

## Important Rules

- **Local only.** No `gh`, no `git push`, nothing created on GitHub. Never invoke the GitHub-pipeline
  skills (`upload-issues`, `execute-issues`, `release-version`).
  Never write `#<number>` in a commit message: once the branch reaches GitHub, `#2` links the
  commit to issue #2 (and `Closes #2` / `Fixes #2` / `Resolves #2` closes it). Refer to MC ids
  and to review findings as `finding N`.
- **Orchestrate, don't reimplement.** Call `generate-issues`, `track-issues-local`,
  `execute-issues-local` — never inline their logic.
- **One phase per run.** Never a range and never "the rest of the roadmap."
- **Stop before release.** Never bump the version, tag, or run `/release-version-local`.
- **Abort on failure.** A stage that fails validation stops the chain; the branch stays green.
- **Don't redo a finished phase.** If the phase is already released or fully closed, stop and
  confirm the target.
- **Idempotent-friendly.** `track-issues-local` only adds missing rows and `execute-issues-local`
  skips `closed` issues, so a re-run of a partial phase picks up where it left off.
- **Ask on ambiguity.**
