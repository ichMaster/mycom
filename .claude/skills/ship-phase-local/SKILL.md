---
name: ship-phase-local
description: Local copy of /ship-phase - the full delivery pipeline over the roadmap without GitHub. For a version (v1), a phase (v1.2), a range, or an explicit list of phases - RECONCILE, generate-issues, track-issues-local (tracker file on disk instead of GitHub issues), execute-issues-local, review-and-fix-issues, UPDATE DOCS (README + docs/ + roadmap status), release-version-local A.B.0 (local commit + tag, per PHASE), VALIDATION DOCS (a human review checklist + agent UI test cases). Opt-in HARDEN at the end via harden-findings-local. Nothing is pushed; works in a cloud session.
---

# Skill: Ship Phase Locally — the full delivery pipeline, no GitHub

The same SDLC loop as `/ship-phase`, but everything happens in the local repository: the issues of
a phase live in a **tracker file on disk** instead of GitHub issues, commits and release tags stay
local, and nothing is pushed. Use it when GitHub issues are not wanted, or in a Claude Code cloud
session (there `gh issue` is blocked and tag pushes are rejected). Publishing (`git push`) is a
separate decision of the user.

**Versions contain phases; each phase is released; the next phase is generated only after the
previous one is implemented and fixed** — reconciled against the real (post-fix) implementation.
Hardening of deferred findings is an **opt-in, end-of-scope** step, never automatic.

> **Terminology (per [spec/roadmap.md](../../../spec/roadmap.md)):** a **version** is a top-level
> roadmap block `vA` (v0 — MVP, v1 — First public release, v2 — the AI layer); a **phase** is a
> `vA.B` block inside it, released as `A.B.0` (tag `vA.B.0`). Exception: phase v0.1 released as
> `0.1.1`.

**The loop:**

```
for each PHASE vA.B in scope (roadmap order):
    0. RECONCILE   — ground this phase in the real implementation + all prior fixes
    1. generate-issues vA.B                 → vA.B-issues.md
    2. track-issues-local @…/vA.B-issues.md → vA.B-tracker.md (instead of GitHub issues)
    3. execute-issues-local vA.B            (implement → validate → local commit → mark closed)
    4. review-and-fix-issues vA.B           (review → ranked doc → fix-now fixes → same doc)
    5. UPDATE DOCS — README + docs/ + the phase's status in spec/roadmap.md
    6. release-version-local A.B.0          ← RELEASE PER PHASE (local commit + local tag vA.B.0)
    7. VALIDATION DOCS — vA.B-human-review.md (person) + vA.B-validation.md (agent, through the UI)
→ END OF SCOPE: HARDEN (skill: harden-findings-local) — OPT-IN ONLY (--harden, or ask)
→ REPORT to chat (per version block; overall summary for multi-version scopes; how to publish)
```

This skill is a **thin orchestrator** — it sequences the sub-skills, adds the reconcile gate, the
docs-update gate, the validation docs, and the opt-in hardening sweep, and releases per phase; each sub-skill keeps its
discipline. (For one phase *without* review/docs/release, use `/run-phase-local`.)

> **This pipeline releases locally.** Invoking `/ship-phase-local` is the explicit opt-in to the
> automated per-phase releases (version bump commits + annotated tags in the local repository).
> `release-version-local`'s own rules still hold — it never downgrades and confirms the changelog.

## Usage

```
/ship-phase-local <version|phase|range|list> [--harden]
```

- **A whole version** — `/ship-phase-local v1` — every phase in it (v1.1 → v1.2 → … → v1.18), each
  through its seven steps incl. its own release and validation docs; at the end **ask** whether to run the HARDEN sweep.
- **A single phase** — `/ship-phase-local v1.2` — steps 0–7 for that phase only.
- **A range** — `/ship-phase-local v1.2-v1.5` — phases v1.2…v1.5 in order. A version range
  (`v1-v2`) means every phase of both versions.
- **An explicit list** — `/ship-phase-local v1.2,v1.4` (comma- or space-separated) — exactly those
  phases, executed in **roadmap order**. Each item must resolve to a real roadmap phase.

`--harden` pre-approves the end-of-scope HARDEN sweep (no prompt).

## Instructions

### Step 0: Scope, baseline, and the plan

1. Normalize the argument to an ordered **phase list**: a version (`vA`) expands to its phases from
   [spec/roadmap.md](../../../spec/roadmap.md) (`### vA.B` headings under `## vA`, in file order);
   a range expands inclusively; a list is parsed, normalized (`1.2` → `v1.2`), deduplicated, and
   sorted into roadmap order. Record whether `--harden` was passed.
   - **A list with gaps is legitimate but flag it:** if the list skips phases that are not yet
     released, warn that later phases may depend on the skipped ones and get one confirmation.
2. Confirm we are on the working branch and the tree is clean; establish a **green baseline**
   (`uv run pytest` + `uv run ruff check`). Never start on a red suite — fix a clear flake first or
   surface it. Run every tool through uv, from the project's environment: `uv run pytest`, `uv run ruff check`,
   `uv run --group docs mkdocs build --strict`. A bare `pytest` may be a global one without the
   project's dependencies (a cloud VM has one). In a cloud session the SessionStart hook
   (`.claude/hooks/cloud-setup.sh`) has already run `uv sync --all-groups`. The full suite takes
   about 2.5 minutes, longer than the default 2-minute command timeout of a cloud session: run it
   with a 10-minute Bash timeout (600000 ms).
3. **Odd phases develop, even phases fix** (from v1 on, per the roadmap's Versioning rule). A version or range
   expands to both kinds, in roadmap order. A **reserved** phase (`🔒 reserved`; `vA.B` with B even, or the
   version's last phase) is a **fix phase**. It runs the same steps, but `generate-issues` takes its issues only
   from the validation of the phase it follows. Those are every `FAIL` in the Results table of
   `vA.(B-1)-validation.md`, every problem noted in a Comments line of `vA.(B-1)-human-review.md`, and the row in
   [spec/validation-log.md](../../../spec/validation-log.md). Nothing new is built. For a version's last phase
   (v1.18, v2.8), the version-wide validation is run first. **If that validation has not been run yet** (the log
   row's Agent run and Human review are both `—`), do not start the fix phase. Stop at the phase boundary, and
   offer to run the agent validation now or to wait for the owner's review. When a fix phase starts, set its
   roadmap status from `🔒 reserved` to `⏳ planned`.
4. **Skip already-shipped phases.** A phase is shipped if its release tag `vA.B.0` exists (v0.1:
   `v0.1.1`) **or** `RELEASE.txt` has its `Version A.B.0` block — in a cloud session tags are never
   pushed and may be missing, the file is always there. A phase partially done (issues file or
   tracker exist but no release) resumes from its remaining steps — each sub-skill is idempotent
   (`generate` asks overwrite, `track` only adds missing rows, `execute` skips closed issues,
   `release` refuses a downgrade).
5. **Show the plan once** (phases, the seven steps and their side effects: tracker files, one local
   commit per issue, per-phase local release tags, the validation docs, nothing pushed), then run. Do not ask for
   confirmation of the plan — invoking the skill is the approval; pause only for the genuine
   blockers in the rules below.

### Step 1: For each phase — the seven steps, gated

Run the phases **strictly in sequence** — phase N+1 starts only after phase N is **released**.
Invoke each sub-skill via the **Skill tool** (it loads that skill's instructions; follow them
fully).

**0. RECONCILE** — carried out **during `generate-issues` Step 0**: before decomposing `vA.B`, read
   (a) the **real current code** of the components it touches, (b) prior
   `spec/roadmap/implementation/*-execution-report.md`, and (c) prior
   `spec/roadmap/implementation/*code-review*.md` — especially their **"Fixes applied"** and
   **"Architecture impact"** notes. Where fixes drifted the code from `spec/architecture.md`, the
   implementation is ground truth; doc corrections ride along in the seam-touching issue.
1. **`generate-issues vA.B`** → `spec/roadmap/implementation/vA.B-issues.md`. (It suggests
   `/upload-issues` as the next step; in this pipeline the next step is step 2 below.)
2. **`track-issues-local @spec/roadmap/implementation/vA.B-issues.md`** →
   `spec/roadmap/implementation/vA.B-tracker.md`.
3. **`execute-issues-local vA.B`** → implement → validate → local commit → mark closed in the
   tracker, for each issue in dependency order (one issue = one commit), then
   `vA.B-execution-report.md`.
4. **`review-and-fix-issues vA.B`** → code review, the criticality-ranked recommendations doc, the
   **fix-now** fixes only (with regression tests, LLM mocked), results recorded **in that same
   doc** (incl. "Architecture impact" notes). Deferred findings stay deferred — they are the HARDEN
   sweep's input. (This skill commits locally and never pushes; it is shared with `/ship-phase`.)
5. **UPDATE DOCS** — bring the documentation in line with what the phase *actually shipped*, before
   the release freezes it:
   - **`README.md`**: features, key bindings, usage, install — only what now really works. (The
     version string itself is bumped by `release-version-local` in the next step.)
   - **`docs/`**: `docs/` documents the **actual implemented code** — add or refresh the pages for
     this phase's functionality (and `mkdocs.yml` nav), verify `uv run --group docs mkdocs build --strict` passes.
   - **`spec/roadmap.md`** — mark the phase completed, in three places:
     - the phase's `**Status:**` line becomes ``✅ completed — released `vA.B.0` on YYYY-MM-DD. Records: [issues](roadmap/implementation/vA.B-issues.md) · [execution report](roadmap/implementation/vA.B-execution-report.md) · [code review](roadmap/implementation/vA.B-code-review.md).``
       (add a sentence after it for a task that was only partly done or finished elsewhere);
     - the phase's row in the `## Status` table becomes `✅ completed` with the release
       `` `vA.B.0` (YYYY-MM-DD) ``;
     - the text above that table names what is now built, the latest release and the next phase.

     Tasks stay plain bullets; headings get no marker. Wrap at about 115 columns. Update only
     English documents — the Ukrainian copies in `spec/history/` are an archive.
   - Commit as a `docs:` commit. If the phase changed nothing user-visible, still commit the roadmap
     status, and say so in the report.
6. **`release-version-local A.B.0`** → bump `VERSION`/`README.md`/`pyproject.toml`/`uv.lock`/
   `RELEASE.txt`, commit, create the annotated tag `vA.B.0` locally. **Release per phase.**

7. **VALIDATION DOCS** — the last step of the phase: two files in `spec/roadmap/implementation/`
   for checking the released phase through its user interface, written from what *actually shipped*
   (issues, execution report, code review, `docs/`). English only. Examples:
   [v1.1-human-review.md](../../../spec/roadmap/implementation/v1.1-human-review.md) and
   [v1.1-validation.md](../../../spec/roadmap/implementation/v1.1-validation.md).
   - **`vA.B-human-review.md`** — a short manual checklist for the user, titled `vA.B — Human
     Review`. The goal is to confirm every feature of the phase is there and works, not to test in
     depth. A header with the release and links to the phase records; a **Setup** section with a
     one-line shell command that builds a fixture directory with every kind of entry the checks
     need; one section per feature; a final **Overall look** (80×24 and a wide terminal, older
     features still work) and **Result** section. Every check is a `- [ ]` item (the user marks
     `- [x]`) followed by an indented `  - Comments:` line for the user's notes.
   - **`vA.B-validation.md`** — test cases for an AI agent that checks the phase the way a user
     would: start the real app in a terminal, press keys, read the screen. Titled `vA.B — Agent
     Validation`, linking the human review file. It contains:
     - **How to run** — the harnesses with exact commands: **A. tmux** (primary: a detached session
       of a fixed size, e.g. `-x 80 -y 24`, `HOME` pointed at a temp dir so the user's state and
       config are untouched, `send-keys` key names, `capture-pane -p` for text and `-e` for
       colours, resize, stop); **B. Textual Pilot** (`run_test(size=…)` + `save_screenshot` SVG,
       for exact cells and colours — it bypasses the terminal, so not for key encoding);
       **C. computer use** (only on the user's computer: real terminal, real font and pixels, real
       key encoding). Plus how to record results.
     - A **fixture and colour reference** when the phase changes what the screen shows.
     - **Test-case tables** per feature, one row per case: a stable ID (`<AREA>-NN`), the exact
       steps (key names as the harness sends them), and the expected result in text *and* visually
       (colours as hex, position, layout). Mark cases that need harness C with **C**.
     - A **Visual layout** section: both sizes (80×24 and ~200 columns), nothing shifts when an
       overlay or dialog opens (compare captures row by row), no stray glyphs or scrollbars, text
       fits inside borders, dialogs centred.
     - A **Regression smoke** section for the older features the phase touched.
     - A **Results** table (ID · Result · Evidence · Comments) covering every case, and a summary
       line.
   - **Verify the harness before writing it down:** start the app with the documented tmux commands
     in this session, press the keys of a few cases, and capture the screen, so the commands and
     the expected text are real. A defect seen while doing so goes into the Results table as
     `FAIL (seen while writing this file)` with the evidence and is listed in the report — do not fix
     it in this step. Stop the tmux sessions you started.
   - Do not link either file from `docs/` (they are records, not user documentation).

   **7b. LOG THE NEW FILES — mandatory, every time.** Whenever this pipeline creates a validation file
   (`vA.B-validation.md`, `vA.B-human-review.md`, or a version-wide `vA-validation.md` /
   `vA-human-review.md`), it writes a row for it in [spec/validation-log.md](../../../spec/validation-log.md)
   in the same step, before committing. The step is not done until the row exists.
   - **New row** (one per phase, in roadmap order, in the `## Log` table):
     ``| vA.B (`A.B.0`) | [vA.B-validation.md](roadmap/implementation/vA.B-validation.md) · [vA.B-human-review.md](roadmap/implementation/vA.B-human-review.md) | <today YYYY-MM-DD> | — | — | vA.B+1 🔒 reserved | — |``
     For a version's last phase the fix phase is the version validation itself (e.g. `v1.18 🔒 reserved`).
     Write only facts: `—` for anything that has not happened yet, no findings or guesses in any column.
   - **Fix phase** (`vA.B`, B even, fixing `vA.(B-1)`): add its own row as above, and in the row of
     `vA.(B-1)` set the Fix phase cell to `vA.B ✅ released A.B.0`.
   - **A file already has a row** (rewritten, not new): keep the row and leave Created as it was.
   - Commit both validation files and the log together as one `docs:` commit after the release tag;
     the tag stays on the release commit.

Gate the hand-offs: track only after generate wrote the file; execute only after the tracker
exists; review only after execute closed every tracker row with a green report; docs only after
the review's fix-now items are committed; **release only after the docs commit and a green suite**;
validation docs only after the release; the commit only after their row is in
`spec/validation-log.md`; the **next phase only after this one's validation docs and log row
are committed**.

### Step 2: END OF SCOPE — HARDEN (opt-in only)

When the scope's last phase is released, the deferred 🔴 HIGH / 🟠 MEDIUM findings accumulated in the
run's code-review reports *may* be swept — **but only with explicit user consent**:

- **`--harden` was passed** → the sweep is pre-approved; run it.
- **No flag** → **ask the user now** (one clear question listing the outstanding HIGH/MEDIUM
  findings and their sources): run the hardening sweep, or skip? If declined — or no approval is
  available — skip it.
- **Never run HARDEN un-asked.**

**When approved**, invoke **`harden-findings-local <scope> --release`** via the Skill tool and
follow its instructions fully. It fixes every still-unfixed 🔴 HIGH / 🟠 MEDIUM finding (each with a
regression test, one focused commit), updates the reports in place, refreshes README/docs if
behavior changed, and ships the result as a local **`C` patch release** on the scope's latest phase.

### Step 3: REPORT to chat

After the scope (and its HARDEN sweep, if approved), **report to chat** (not a file):
- **Per phase:** MC id range + tracker path, execution commit range + test/lint status, review
  finding counts (**fixed-now / deferred**, with homes), any **Architecture impact** deltas, the
  docs updated, the local release tag, the validation docs (case count, any `FAIL` seen
  while writing them), and the row written to `spec/validation-log.md`.
- **HARDEN outcome:** ran (findings fixed, the patch tag) / declined / not offered — plus the
  still-outstanding HIGH/MEDIUM findings and their homes if skipped.
- **Rollup:** what the scope delivered against its roadmap goal(s).
- **Publishing:** nothing was pushed. List what is unpublished (commits ahead of the remote, the
  new local tags) and the commands: `git push` for the branch, `git push origin vA.B.0 …` for the
  tags. In a cloud session the session pushes its own branch, tag pushes are rejected — the tags
  have to be created from a local checkout after merging.

For a multi-version scope, group the per-phase lines under their version and add a short overall
summary (phases shipped, phases skipped as already released, anything stopped early, what's next).

## Important Rules

- **Local only.** No `gh` call, no `git push`, no GitHub issues, labels or comments — in any step,
  including the sub-skills this pipeline invokes (all of them are local: `generate-issues`,
  `track-issues-local`, `execute-issues-local`, `review-and-fix-issues`, `release-version-local`,
  `harden-findings-local`). Issue status lives only in the tracker file; nothing reads issue state
  from GitHub. Never invoke the GitHub-pipeline skills (`upload-issues`, `execute-issues`,
  `run-phase`, `release-version`, `harden-findings`, `ship-phase`) from this pipeline, even when a
  shared skill's text suggests one of them as a next step.
  Never write `#<number>` in a commit message: once the branch reaches GitHub, `#2` links the
  commit to issue #2 (and `Closes #2` / `Fixes #2` / `Resolves #2` closes it). Refer to MC ids
  and to review findings as `finding N`.
- **Release per PHASE (`A.B.0`)** — after that phase is built, reviewed, its fix-now items fixed,
  and its docs updated. Never batch several phases into one release; never release mid-phase.
- **Docs before the tag.** Step 5 is a gate: a release never ships with a README or `docs/` that
  describe code that doesn't exist (or omit code that does), and the roadmap status matches.
- **HARDEN is end-of-scope and OPT-IN only.**
- **Next phase only after the previous is released and its validation docs are committed.**
- **Validation docs are the last step of every phase** (step 7): a human review checklist and agent
  UI test cases, in English, with the harness verified in this session, and a row in
  `spec/validation-log.md` written in the same step (7b) for every new validation file.
- **Odd phases develop, even phases fix.** A reserved fix phase builds only what its validation found,
  and never starts before that validation has been run.
- **Reconciliation is step 0 of every phase** (during `generate-issues` Step 0).
- **Sequential and gated.** Never start a step whose predecessor didn't finish cleanly; never
  interleave two phases' pipelines.
- **Stop on failure — do not paper over it.** If any sub-skill fails, or any fix hits a red
  `pytest`/`ruff`, halt, report what completed and what remains, and let the user decide. Never
  release a phase whose suite isn't green.
- **Every fix ships a regression test**, the LLM is always mocked (the `LLMClient` seam), the
  `claude` binary is faked, and the suite stays green and deterministic.
- **Surface real decisions.** Pause for an **overwrite/reuse** prompt, a **gapped phase list**, the
  **HARDEN approval question**, a held finding, or any execution/validation failure. No routine
  plan confirmation.
- **Delegate, never duplicate.** This skill only sequences the sub-skills and adds the gating plus
  the docs and validation-docs steps. IDs stay in the `MC-xxx` namespace, shared with the GitHub pipeline.
- **Ask on a bad target.** If any argument doesn't resolve to a real roadmap version or phase, ask.
