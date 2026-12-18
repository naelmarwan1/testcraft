#!/usr/bin/env bash
set -euo pipefail
"$(dirname "$0")/../lib/copy-example.sh" playwright-todo
printf 'package-lock.json\ntest-results/\nplaywright-report/\n' >> .git/info/exclude
npm install --silent --no-audit --no-fund
npx playwright install chromium >/dev/null
