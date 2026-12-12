# Validation Log — MyCom

One row per validation of a released phase through its user interface. It records:

- which validation files were written and when;
- when the agent validation and the human review were run, and their results;
- which reserved fix phase in [roadmap.md](roadmap.md) took the failures.

The rule behind it (see [roadmap.md](roadmap.md), Versioning): from v1 on, **odd phases develop and even phases
fix**. A development phase `vA.B` ships with `vA.B-validation.md` (agent test cases) and `vA.B-human-review.md`
(the owner's checklist) in [roadmap/implementation/](roadmap/implementation/). The reserved phase `vA.B+1` is
built from what they find. Each version ends with a reserved phase (v1.18, v2.8) that validates the whole version
again.

`/ship-phase-local` adds a row when it writes the validation files (step 7). The row is updated when a validation
is run and when its fix phase ships.

## Columns

| Column | Meaning |
|---|---|
| Phase | The phase under validation, with its release |
| Validation files | The agent file and the human file |
| Created | The date the validation files were written |
| Agent run | The date of the agent run, its harness (tmux, Pilot, computer use) and the result as `P/F/B` (pass, fail, blocked), or `—` if not run yet |
| Human review | The date of the review and its result, or `—` if not done yet |
| Fix phase | The roadmap phase that takes the failures, and its state: 🔒 reserved, ⏳ planned, ✅ released `vA.B.0` |
| Notes | Known failures and anything left open |

## Log

| Phase | Validation files | Created | Agent run | Human review | Fix phase | Notes |
|---|---|---|---|---|---|---|
| v1.1 (`1.1.0`) | [v1.1-validation.md](roadmap/implementation/v1.1-validation.md) · [v1.1-human-review.md](roadmap/implementation/v1.1-human-review.md) | 2026-12-11 | — (2 FAIL seen while writing: VIS-02, VIS-03) | — | v1.2 🔒 reserved | VIS-02: the footer and list move up one row while quick search is open. VIS-03: a horizontal scrollbar under the list at 80×24. |

v0 (v0.1–v0.6) was released before this rule and has no validation files. The whole-version validation in v1.18
covers it again, since v1 builds on all of v0.
