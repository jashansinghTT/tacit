#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

# Review a web branch exactly as committed, on its mock: export web/ at REF from git into a cache dir,
# install it once per commit, serve it with VITE_TT_ROBOTICS_MOCK=1 on :5729 and run QA's browser suite
# (web/e2e/v2, light and dark) against it. Never touches the branch's worktree.
#
#   tests/e2e/v2/tools/review-ui.sh [REF] [playwright args…]      # REF defaults to v2/ui
#
# Screenshots and results: $QA_EVIDENCE/pw/review-<sha>-mock/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"   # this script's checkout (any worktree sees the same refs)
source "$ROOT/.orchestration/v2/env.sh"
REF="${1:-v2/ui}"; shift || true
SHA="$(git -C "$ROOT" rev-parse --short "$REF")"
DIR="$HOME/.cache/tt-robotics-qa/review/$SHA"
if [ ! -d "$DIR/web/node_modules" ]; then
  rm -rf "$DIR" && mkdir -p "$DIR"
  git -C "$ROOT" archive "$SHA" web | tar -x -C "$DIR"
  (cd "$DIR/web" && npm ci --no-audit --no-fund >/dev/null)
fi
cd "$(dirname "$0")/../../../../web"
QA_MOCK=1 QA_WEB_DIR="$DIR/web" QA_RUN_STAMP="review-$SHA" npx playwright test -c e2e/v2/qa.config.ts "$@"
