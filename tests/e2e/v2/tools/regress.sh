#!/usr/bin/env bash
# Regression on a merge (Done 6): every suite in a Tacit checkout and the tt-cli branches, with counts.
#
#   tests/e2e/v2/tools/regress.sh [TACIT_CHECKOUT]      # default: this worktree (main merged into v2/qa)
#
# Appends one table to $QA_EVIDENCE/RESULTS.md and keeps each suite's output in
# $QA_EVIDENCE/regress/<UTC>/. Never writes tracked files: the web build goes to a temp outDir, Playwright
# output to the evidence folder. TT_CLI_WORKTREES (space separated) adds `uv run pytest` per tt-cli branch.
set -uo pipefail
source "$HOME/tacit/.orchestration/v2/env.sh"
ROOT="$(cd "${1:-$(dirname "$0")/../../../..}" && pwd)"
EVID="${QA_EVIDENCE:-$HOME/tacit/.orchestration/v2/evidence/qa}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$EVID/regress/$STAMP"
mkdir -p "$OUT"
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
if [ "$ROOT" != "$HOME/tacit" ]; then
  mkdir -p "$ROOT/data/models" && ln -sf "$HOME"/tacit/data/models/*.task "$ROOT/data/models/" 2>/dev/null
fi
# Python: the root project when it exists (DECISIONS 4), else the shared venv with this checkout first on the path.
if [ -f "$ROOT/pyproject.toml" ]; then
  suite backend "$ROOT" uv run pytest backend/tests -q -p no:cacheprovider
  suite sim "$ROOT" uv run pytest sim/tests -q -p no:cacheprovider
else
  suite backend "$ROOT" env PYTHONPATH="$ROOT/backend:$ROOT/sim" "$HOME/tacit/.venv/bin/python" -m pytest backend/tests -q -p no:cacheprovider
  suite sim "$ROOT/sim" env PYTHONPATH="$ROOT/sim" "$HOME/tacit/.venv/bin/python" -m pytest tests -q -p no:cacheprovider
fi
suite e2e-v2-self "$ROOT" uv run --project tests/e2e/v2 pytest tests/e2e/v2 -m offline -q

# Web: static checks, a build into a temp dir, the mock e2e (smoke project), the v2 QA checks on the mock.
if [ ! -d "$ROOT/web/node_modules" ]; then (cd "$ROOT/web" && npm ci --no-audit --no-fund) >"$OUT/npm-ci.log" 2>&1; fi
suite web-typecheck "$ROOT/web" npm run typecheck
suite web-lint "$ROOT/web" npm run lint
suite web-build "$ROOT/web" npx vite build --outDir "$OUT/dist" --emptyOutDir
suite web-mock-e2e "$ROOT/web" npx playwright test --project=smoke --reporter=list --output="$OUT/pw-smoke"
if [ -f "$ROOT/web/e2e/v2/qa.config.ts" ]; then
  suite web-v2-qa-mock "$ROOT/web" env QA_MOCK=1 npx playwright test -c e2e/v2/qa.config.ts --reporter=list
fi

for wt in ${TT_CLI_WORKTREES:-}; do
  suite "tt-cli-$(basename "$wt")" "$wt" uv run pytest -q -p no:cacheprovider
done

{
  echo
  echo "## Regression $STAMP · $(git -C "$ROOT" rev-parse --abbrev-ref HEAD)@$(git -C "$ROOT" rev-parse --short HEAD)"
  echo
  echo "| Suite | Result | Counts | Time | Log |"
  echo "|---|---|---|---|---|"
  printf '%s\n' "${ROWS[@]}"
} | tee -a "$EVID/RESULTS.md"
