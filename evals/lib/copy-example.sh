#!/usr/bin/env bash
# Copy an example repository into the eval workspace (the current directory) as a fresh git repo.
# PLANTED.md is left out so the agent cannot read the answers.
# Usage: copy-example.sh <example-name> [--venv]
set -euo pipefail
name="$1"
src="$(cd "$(dirname "$0")/../../examples/$name" && pwd)"
cp -R "$src/." .
rm -rf PLANTED.md .venv node_modules test-results playwright-report package-lock.json .pytest_cache
if [ "${2:-}" = "--venv" ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt
fi
git init -q
printf '.venv/\nnode_modules/\n.pytest_cache/\n__pycache__/\n' > .git/info/exclude
git add -A
git -c user.name=eval -c user.email=eval@example.invalid -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -qm "example: $name"
