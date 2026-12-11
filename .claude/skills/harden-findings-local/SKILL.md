---
name: harden-findings-local
description: Local copy of /harden-findings - sweep the code-review reports for still-unfixed HIGH/MEDIUM findings, fix each with a regression test, update the reports in place, and (opt-in) cut a local patch release via /release-version-local. Never pushes. Runs standalone, or invoked by /ship-phase-local after user approval.
---

# Skill: Harden Findings Locally

Close out the serious code-review findings that were **deferred**: sweep the review reports, fix
every remaining **🔴 HIGH / 🟠 MEDIUM** finding with a regression test, record the results in the
same reports, and optionally cut a local `C` patch release. Same rules as `/harden-findings`, but
nothing is pushed and the release goes through `/release-version-local`.

Invoking this skill **is** the user's consent to harden — it never runs implicitly.
(`/ship-phase-local` invokes it only after its own `--harden` flag or an explicit user approval at
the scope boundary.)

## Usage

```
/harden-findings-local [scope] [--release]
```

- `scope` — optional filter: a version (`v1`), a phase (`v1.2`), or omitted → **all**
  `spec/roadmap/implementation/*code-review*.md` reports.
- `--release` — after fixes land, cut the local `C` patch release automatically (e.g. `1.3.0` →
  `1.3.1`, tag `v1.3.1`). Without it, finish by **recommending** `/release-version-local`.

## Instructions

### Step 0: Baseline and the finding list

1. Confirm the working branch and a clean tree; establish a **green baseline** (`uv run pytest` +
   `uv run ruff check`; always through `uv run`, see `/ship-phase-local` Step 0). Never harden on a red suite — fix a clear flake first (own commit) or surface it.
2. **Collect** the code-review reports: `spec/roadmap/implementation/*code-review*.md`, filtered by
   `scope` if given.
3. **Select** every finding with severity **🔴 HIGH or 🟠 MEDIUM** whose **Status is not FIXED**
   (pending/`⏳ deferred`) — regardless of its `DEFER → <home>` recommendation. Ignore 🟡 LOW. Order
   the queue **HIGH before MEDIUM**, then by report.
4. Show the queue (finding, severity, source report, proposed fix) — then proceed. If the queue is
   empty, say so and stop.

### Step 1: Fix each finding, gated

For each finding in order:

1. **Implement the fix** following `CLAUDE.md` + `spec/architecture.md`. Minimal and focused — one
   finding, one change.
2. **Add a regression test that would have caught the bug.** The **LLM is always mocked** (the
   `LLMClient` seam) and the `claude` binary is faked — no paid or networked call.
3. **Validate:** `uv run pytest` (green, deterministic) + `uv run ruff check`. Only commit code that passes.
4. **Commit** one focused change referencing the finding (`fix(<area>): … (code review vA.B, finding N)`), with
   the `Co-Authored-By` trailer. A **seam change** carries its `spec/architecture.md` update **and**
   contract test in the same commit. Do not push.
5. **Update the source report in place:** flip the finding's **Status** to `✅ FIXED — <commit>`,
   extend its **"Fixes applied"** section (change, test, verification), and add an **"Architecture
   impact"** note if the fix changed documented behavior/contracts. If the finding was homed to a
   later roadmap item, note there that this scope is **already addressed**.

**Escape hatch:** if a fix can't land safely now (needs a design decision, or would balloon), leave
the finding deferred, record *why* it's held in the report, and surface it to the user.

### Step 2: Final validation + optional local patch release

1. Re-run the **full suite** once — green and deterministic — plus `ruff check`.
2. **Docs check:** if any fix changed user-visible behavior, update `README.md` and the affected
   `docs/` pages before releasing.
3. Commit the report (and docs) updates as a `docs:` commit. Do not push.
4. **Release:** if `--release` was passed (or the user confirms when asked), invoke
   `release-version-local` for the `C` patch bump on the affected released phase. Otherwise
   recommend the command and stop.

### Step 3: Report to chat

Summarize: findings fixed (severity, commit each), findings **held** (with why), LOW findings
untouched (with homes), final suite/lint status, docs updated (or not needed), the local patch tag
(or the recommended `/release-version-local` command), and that nothing was pushed (to publish:
`git push && git push --tags`).

## Important Rules

- **Local only.** No `git push`, no `gh`.
  Never write `#<number>` in a commit message: once the branch reaches GitHub, `#2` links the
  commit to issue #2 (and `Closes #2` / `Fixes #2` / `Resolves #2` closes it). Refer to MC ids
  and to review findings as `finding N`.
- **Only HIGH and MEDIUM.** LOW findings stay deferred to their documented homes.
- **Invocation = consent.** This skill never runs implicitly.
- **One finding = one focused commit**, each with a regression test; LLM mocked, `claude` faked.
- **Green before, green after.**
- **Update the same review docs in place** — status + "Fixes applied" + "Architecture impact".
- **Contracts stay recorded.** A seam change updates `spec/architecture.md` + its contract test in
  the same commit.
- **Docs before a release.**
- **Release only with consent** (`--release` or an explicit confirmation), only as a `C` patch on an
  already-released phase.
- **Stop on failure.** A red `pytest`/`ruff` halts the sweep — report what landed and what remains.
