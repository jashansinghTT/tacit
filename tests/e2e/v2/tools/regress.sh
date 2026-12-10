#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

# Regression on a merge (Done 6): every suite in a TT-Robotics checkout and the tt-cli branches, with counts.
#
#   tests/e2e/v2/tools/regress.sh [TT_ROBOTICS_CHECKOUT]      # default: this worktree (main merged into v2/qa)
#
# Appends one table to $QA_EVIDENCE/RESULTS.md and keeps each suite's log in $QA_EVIDENCE/regress/<UTC>/
# (committed by the lead, so logs only). The web build and Playwright artifacts go to
# ~/.cache/tt-robotics-qa/regress/<UTC>/; nothing is written into the checkout. TT_CLI_WORKTREES (space separated) adds `uv run pytest` per tt-cli branch.
set -uo pipefail
# Run from a copy: bash reads a script as it goes, so editing this file mid-run would break the run.
if [ -z "${REGRESS_COPY:-}" ]; then
  copy="$(mktemp /tmp/regress.XXXXXX.sh)"; cp "$0" "$copy"
  REGRESS_COPY=1 REGRESS_ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)" exec bash "$copy" "$@"
fi
source "$REGRESS_ROOT/.orchestration/v2/env.sh"
MAIN="$(dirname "$(git -C "$REGRESS_ROOT" rev-parse --path-format=absolute --git-common-dir)")"   # the main checkout
ROOT="$(cd "${1:-$REGRESS_ROOT}" && pwd)"
EVID="${QA_EVIDENCE:-$REGRESS_ROOT/.orchestration/v2/evidence/qa}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$EVID/regress/$STAMP"                       # logs only: this folder is committed as evidence
SCRATCH="$HOME/.cache/tt-robotics-qa/regress/$STAMP"   # build output and Playwright artifacts, never committed
mkdir -p "$OUT" "$SCRATCH"
AT="$(git -C "$ROOT" rev-parse --abbrev-ref HEAD)@$(git -C "$ROOT" rev-parse --short HEAD)"   # what is tested
ROWS=()

count() {  # summarise a log: pytest "N passed, M failed" or Playwright "N passed (…)", else the exit code
  local log="$1" rc="$2" s
  s="$(grep -Eo '[0-9]+ (passed|failed|skipped|errors?|xfailed|xpassed|flaky|did not run)' "$log" | tail -6 | paste -sd ', ' -)"
  [ -n "$s" ] || s="exit $rc"
  echo "$s"
}

suite() {  # suite <name> <dir> <command…>
  local name="$1" dir="$2"; shift 2
  local log="$OUT/$name.log" t0 rc
  t0=$(date +%s)
  (cd "$dir" && "$@") >"$log" 2>&1
  rc=$?
  ROWS+=("| $name | $([ $rc -eq 0 ] && echo pass || echo '**FAIL**') | $(count "$log" $rc) | $(( $(date +%s) - t0 )) s | \`regress/$STAMP/$name.log\` |")
}

# The backend tests link the MediaPipe models from <checkout>/data/models (gitignored): reuse the main checkout's.
if [ "$ROOT" != "$MAIN" ]; then
  mkdir -p "$ROOT/data/models" && ln -sf "$MAIN"/data/models/*.task "$ROOT/data/models/" 2>/dev/null
fi
# Python: the root project when it exists (DECISIONS 4), else the shared venv with this checkout first on the path.
if [ -f "$ROOT/pyproject.toml" ]; then
  # --frozen needs a lock: main tracks none for the root project, so lock afresh and take the generated file away
  # again (the checkout stays as it was)
  if git -C "$ROOT" ls-files --error-unmatch uv.lock >/dev/null 2>&1; then
    suite backend "$ROOT" uv run --frozen pytest backend/tests -q -p no:cacheprovider
  else
    had_lock=$([ -e "$ROOT/uv.lock" ] && echo 1)
    suite backend "$ROOT" uv run pytest backend/tests -q -p no:cacheprovider
    [ -n "$had_lock" ] || rm -f "$ROOT/uv.lock"
  fi
  # sim keeps its own project (its dev group has trimesh for the web-asset export tests)
  suite sim "$ROOT/sim" uv run --frozen pytest tests -q -p no:cacheprovider   # --frozen: never rewrite sim/uv.lock
else
  suite backend "$ROOT" env PYTHONPATH="$ROOT/backend:$ROOT/sim" "$MAIN/.venv/bin/python" -m pytest backend/tests -q -p no:cacheprovider
  suite sim "$ROOT/sim" env PYTHONPATH="$ROOT/sim" "$MAIN/.venv/bin/python" -m pytest tests -q -p no:cacheprovider
fi
suite e2e-v2-self "$ROOT" uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m offline -q

# Web: static checks, a build into a temp dir, the mock e2e (smoke project), the v2 QA checks on the mock.
if [ ! -d "$ROOT/web/node_modules" ]; then (cd "$ROOT/web" && npm ci --no-audit --no-fund) >"$OUT/npm-ci.log" 2>&1; fi
suite web-typecheck "$ROOT/web" npm run typecheck
suite web-lint "$ROOT/web" npm run lint
if grep -q '"test": "vitest run"' "$ROOT/web/package.json"; then suite web-unit "$ROOT/web" npm test; fi
suite web-build "$ROOT/web" npx vite build --outDir "$SCRATCH/dist" --emptyOutDir
# QA's mock port (5729, also used by the v2 checks below and review-ui.sh; never run them at once): the
# default 5719 may be another card's dev server, which Playwright would silently reuse.
# flows.spec.ts (and learn/exchange) are real-stack suites: they call /api through page.request, past the mock.
MOCK_SPECS=$(cd "$ROOT/web" && ls e2e/*.spec.ts | grep -vE '/(flows|screenshots|learn|exchange)\.spec\.ts$' | tr '\n' ' ')
suite web-mock-e2e "$ROOT/web" env TT_ROBOTICS_E2E_PORT=5729 npx playwright test --project=smoke --reporter=list --output="$SCRATCH/pw-smoke" $MOCK_SPECS
# QA's v2 UI checks, once the checkout's web app is the v2 (Vesper) UI; on the v1 UI they only time out.
if [ -f "$ROOT/web/e2e/v2/qa.config.ts" ] && grep -q '"@tenstorrent/vesper"' "$ROOT/web/package.json"; then
  suite web-v2-qa-mock "$ROOT/web" env QA_MOCK=1 QA_EVIDENCE="$SCRATCH" npx playwright test -c e2e/v2/qa.config.ts --reporter=list
fi

for wt in ${TT_CLI_WORKTREES:-}; do
  suite "tt-cli-$(basename "$wt")" "$wt" uv run pytest -q -p no:cacheprovider
done

{
  echo
  echo "## Regression $STAMP · $AT"
  echo
  echo "| Suite | Result | Counts | Time | Log |"
  echo "|---|---|---|---|---|"
  printf '%s\n' "${ROWS[@]}"
} | tee -a "$EVID/RESULTS.md"
