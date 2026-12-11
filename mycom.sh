#!/usr/bin/env bash
# Start MyCom from any directory.
#
# A panel with no saved state opens in the directory this script is run from; otherwise
# the panel restores its saved path from ~/.config/mycom/state.db. The script can be
# run in place or symlinked into a directory on PATH, e.g.:
#   ln -s "$PWD/mycom.sh" ~/.local/bin/mycom
#
# Logging env vars pass through unchanged:
#   MYCOM_LOG_LEVEL=DEBUG MYCOM_LOG_FILE=/tmp/mycom.log ./mycom.sh
set -euo pipefail

# Resolve the real location of this script, following symlinks, to find the project.
src="${BASH_SOURCE[0]}"
while [ -L "$src" ]; do
  dir="$(cd -P "$(dirname "$src")" && pwd)"
  src="$(readlink "$src")"
  [[ "$src" != /* ]] && src="$dir/$src"
done
PROJECT_DIR="$(cd -P "$(dirname "$src")" && pwd)"

if ! command -v uv >/dev/null 2>&1; then
  echo "mycom.sh: 'uv' not found on PATH. Install it: https://docs.astral.sh/uv/" >&2
  exit 1
fi

# --project selects the environment without changing the working directory, so a panel
# with no saved state starts where the user is. --quiet keeps uv's sync messages off the screen.
exec uv run --quiet --project "$PROJECT_DIR" mycom
