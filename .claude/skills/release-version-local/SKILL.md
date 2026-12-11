---
name: release-version-local
description: Local copy of /release-version - bump the project version, update all version files, add a RELEASE.txt entry, commit, and create an annotated tag locally. Never pushes.
---

# Skill: Release Version Locally

Bump the project version, update all version references, write release notes, commit, and tag —
all in the local repository. Same rules as `/release-version`, without the push: the commit and the
tag stay local until the user publishes them.

## Usage

```
/release-version-local <version> [changelog line 1; changelog line 2; ...]
```

Examples:
- `/release-version-local 1.1.0` -- bump to 1.1.0, prompt for changelog
- `/release-version-local 1.1.0 File masks engine, quick search, highlighting` -- bump with provided changelog items

If no changelog items are provided, analyze recent commits since the last release to
auto-generate the changelog.

Version notation `A.B.C`: `A` = roadmap version, `B` = phase within that version, `C` =
post-release fix on that phase. Roadmap phase `vA.B` → semver `A.B.0`; a fix after it bumps `C`.
Releases are cut per phase ([spec/roadmap.md](../../../spec/roadmap.md)). **Never change the
version without explicit user confirmation** (invoking `/ship-phase-local` is that confirmation for
its per-phase releases).

## Instructions

### Step 0: Parse arguments

1. Extract the target version from the first argument (e.g. `1.1.0`).
2. Remaining arguments (separated by `;`) become changelog bullet points.
3. Validate the version format `X.Y.Z` (semver).

### Step 1: Verify prerequisites

1. Confirm we are on the expected branch.
2. Confirm the working tree is clean (`git status`) -- if dirty, ask the user whether to include
   uncommitted changes.
3. Find the current version from `VERSION` (authoritative), then `RELEASE.txt`, then the latest git
   tag. In a cloud session tags may be missing (they are never pushed from there), so do not rely on
   tags alone.
4. Verify the new version is greater than the current version.

### Step 2: Generate changelog (if not provided)

1. Find the previous release point: the latest `vX.Y.Z` tag if it exists, otherwise the commit that
   last changed `VERSION` (`git log -1 --format=%h -- VERSION`).
2. Collect commits since then: `git log --oneline <point>..HEAD`.
3. Summarize the changes into concise bullet points (group related commits; reference the roadmap
   phase `vA.B` where relevant).
4. Show the generated changelog to the user and ask for confirmation.

### Step 3: Update version files

1. **`VERSION`**: the bare version string, e.g. `1.1.0`.
2. **`README.md`** (if present): update the version reference.
3. **`pyproject.toml`**: update the `version = "..."` field.
4. **`uv.lock`**: run `uv lock` so the `mycom` package's version field matches (no dependency
   upgrades). If `uv lock` cannot run (for example, no network), change the `version` line of the
   `name = "mycom"` package block in `uv.lock` by hand.
5. **`RELEASE.txt`**: prepend a new version block at the top (after the header):

   ```
   Version <version> (YYYY-MM-DD)
   ---------------------------
   - <changelog item 1>
   - <changelog item 2>
   ```

   Use today's date. Keep the existing entries below unchanged.

### Step 4: Commit

```bash
git add VERSION README.md pyproject.toml uv.lock RELEASE.txt
git commit -m "$(cat <<'EOF'
Release v<version>

<1-2 sentence summary of what this release includes>

{Co-Authored-By trailer for the current session}
EOF
)"
```

### Step 5: Tag (local)

```bash
git tag -a v<version> -m "<one-line summary of the release>"
```

Do **not** push the commit or the tag.

### Step 6: Report

```
Released v<version> (local, not pushed)
  Branch: <branch>
  Commit: <short hash>
  Tag:    v<version> (local)
  Files updated:
    - VERSION
    - README.md
    - pyproject.toml
    - uv.lock
    - RELEASE.txt
  To publish: git push && git push origin v<version>
```

In a cloud session, add: the session pushes its branch itself, but tag pushes are rejected there;
create the tag from a local checkout after merging (`git tag -a v<version> <commit>`).

## Important Rules

- **Local only.** Never push the branch or the tag; never call `gh`.
  Never write `#<number>` in a commit message: once the branch reaches GitHub, `#2` links the
  commit to issue #2 (and `Closes #2` / `Fixes #2` / `Resolves #2` closes it). Refer to MC ids
  and to review findings as `finding N`.
- **Never downgrade.** Refuse if the target version is less than or equal to the current version.
- **Clean tree first.** If there are uncommitted changes, ask the user before proceeding.
- **Annotated tags only.** Always use `git tag -a`, never lightweight tags.
- **Don't modify source files.** Only version metadata (VERSION, README.md, pyproject.toml, uv.lock,
  RELEASE.txt), never application code under `mycom/`.
- **Confirm changelog.** If auto-generating the changelog from commits, show it to the user before
  committing.
- **Plain-text release notes.** Keep `RELEASE.txt` plain text.
- **Per-phase releases.** A release closes exactly one roadmap phase (`vA.B` → `A.B.0`); don't
  bundle phases.
