---
name: track-issues-local
description: Local replacement for /upload-issues - register a phase's MC-xxx issues in a tracker file on disk (spec/roadmap/implementation/vA.B-tracker.md) instead of GitHub. No gh, no network.
---

# Skill: Track Issues Locally

Register the issues of one phase in a **local tracker file** instead of creating GitHub issues.
The tracker is the local stand-in for the GitHub issue list: it holds each issue's status, and
`/execute-issues-local` reads and updates it. This skill never calls `gh` and never pushes; it works
the same on a laptop and in a cloud session.

Part of the local pipeline: `/generate-issues` → **`/track-issues-local`** →
`/execute-issues-local` (see `/run-phase-local`, `/ship-phase-local`).

## Usage

```
/track-issues-local <version-issues-file>
```

Example: `/track-issues-local @spec/roadmap/implementation/v1.1-issues.md`

If the issues file does not exist yet, run `/generate-issues` first.

## Instructions

### Step 1: Read the version issues file

Read the provided file (e.g. `spec/roadmap/implementation/v{A.B}-issues.md`) and parse its
**Issues Summary Table**: for each issue its `ID` (MC-xxx), `Title`, `Size` (S/M/L), `Area`,
`Phase`, and `Dependencies` (MC-xxx list). Check that every MC id in the table also has a detailed
section in the file; report any that don't.

### Step 2: Create or update the tracker

Tracker path: `spec/roadmap/implementation/v{A.B}-tracker.md`.

- **No tracker yet:** create it from the template below, every issue with status `open`.
- **Tracker exists** (a resumed or re-generated phase): keep every existing row and its status
  unchanged; add rows only for MC ids that are not in it yet; list MC ids that are in the tracker
  but no longer in the issues file under a `## Removed from the issues file` note instead of
  deleting them. Report what was added.

Template:

```markdown
# Phase v{A.B} -- Local Issue Tracker

**Created:** {YYYY-MM-DD}
**Issues file:** [v{A.B}-issues.md](v{A.B}-issues.md)
**Total issues:** {count}

Statuses: `open` (not started or retried), `closed` (implemented, validated, committed),
`failed` (attempted and reverted; the reason is in the Log). `/execute-issues-local` updates this
file; the Commit column is filled when the execution report is written.

## Issues

| MC ID | Title | Size | Area | Depends on | Status | Closed | Commit |
|-------|-------|------|------|------------|--------|--------|--------|
| MC-045 | {title} | M | ai | MC-044 | open | — | — |

## Log

<!-- /execute-issues-local appends one entry per closed or failed issue -->
```

### Step 3: Commit

Commit the tracker alone as a `docs:` commit (e.g. `docs: track v{A.B} issues locally (MC-045..MC-050)`)
with the session's `Co-Authored-By` trailer. Do not push.

### Step 4: Report

Show the user: the tracker path, the number of issues registered (new vs. already tracked), the
MC id range, and the next step:

```
/execute-issues-local v{A.B}
```

## Important Rules

- **Local only.** Never call `gh`, never push, never create anything on GitHub.
  Never write `#<number>` in a commit message: once the branch reaches GitHub, `#2` links the
  commit to issue #2 (and `Closes #2` / `Fixes #2` / `Resolves #2` closes it). Refer to MC ids
  and to review findings as `finding N`.
- **Never lose status.** Re-running on an existing tracker only adds rows; it never resets a
  `closed` or `failed` issue back to `open`.
- **IDs come from the issues file.** Do not invent or renumber MC ids; `/generate-issues` owns them.
- **One tracker per phase**, next to its issues file.
