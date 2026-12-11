#!/bin/bash
# SessionStart hook. In a Claude Code cloud session (CLAUDE_CODE_REMOTE=true) it installs the
# project environment with uv and puts .venv/bin first on PATH, so pytest, ruff and mkdocs run
# from the project's environment, not the VM's global tools. Locally it does nothing.
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

persist() {  # make a variable available to the shell commands Claude runs later
  [ -n "$CLAUDE_ENV_FILE" ] && echo "export $1" >> "$CLAUDE_ENV_FILE"
}

if uv sync --all-groups --quiet 2>/tmp/mycom-uv-sync.log; then
  echo "Cloud setup: uv sync --all-groups done (Python from .python-version)."
else
  # .python-version pins a Python that uv could not download here: use the VM's own Python.
  # pyproject.toml only requires >=3.11.
  sys_py="$(command -v python3)"
  if [ -n "$sys_py" ] && uv sync --all-groups --quiet --python "$sys_py" 2>>/tmp/mycom-uv-sync.log; then
    persist "UV_PYTHON=\"$sys_py\""
    echo "Cloud setup: .python-version's Python was unavailable; synced with $("$sys_py" --version 2>&1) and set UV_PYTHON."
  else
    echo "Cloud setup FAILED: uv sync did not complete, see /tmp/mycom-uv-sync.log. Run 'uv sync --all-groups' before testing."
    exit 0
  fi
fi
persist "PATH=\"$PWD/.venv/bin:\$PATH\""
exit 0
