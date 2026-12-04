#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

# Make a local TT-Robotics release (DECISIONS 15): a commit on top of a main commit that adds the built web
# UI (web/dist, force-added; main keeps ignoring it), tagged v<version>. tt-cli installs TT-Robotics with
# `uv tool install git+…@<sha>`, which builds the wheel from the git tree, and the wheel needs the UI
# inside (no Node at install). This script never pushes: pushing the tag is the user's.
#
#   deploy/release.sh                 # release `main` as v<version from backend/tt_robotics/__init__.py>
#   deploy/release.sh --ref <commit>  # another base commit
#   deploy/release.sh --force         # move an existing local tag (only if it was never pushed)
#   deploy/release.sh --no-tag        # build and check the release commit, print its sha, tag nothing
#
# It works in a temporary detached worktree, so no checkout (yours or a teammate's) is touched.
# Needs Node 24 and npm (the UI build), git and uv (the wheel check).
set -euo pipefail

REPO="$(git -C "$(dirname "${BASH_SOURCE[0]}")/.." rev-parse --show-toplevel)"
REF=main TAG="" FORCE=0 NOTAG=0
while [ $# -gt 0 ]; do
  case "$1" in
    --ref) REF="$2"; shift 2 ;;
    --tag) TAG="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    --no-tag) NOTAG=1; shift ;;
    -h|--help) sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option $1 (see --help)" >&2; exit 2 ;;
  esac
done

fail() { echo "✗ $1" >&2; shift; for h in "$@"; do echo "→ $h" >&2; done; exit 1; }
step() { echo " ✓ $*" >&2; }

for tool in git node npm uv python3; do
  command -v "$tool" >/dev/null || fail "$tool is not on PATH" "source ~/tt-robotics/.orchestration/v2/env.sh (Node 24, uv)"
done
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
[ "$NODE_MAJOR" = 24 ] || fail "Node $(node --version) found; the release UI is built with Node 24" "put Node 24 first on PATH"

BASE="$(git -C "$REPO" rev-parse --verify "$REF^{commit}")" || fail "no commit $REF"
VERSION="$(git -C "$REPO" show "$BASE:backend/tt_robotics/__init__.py" | sed -n 's/^__version__ = "\(.*\)"$/\1/p')"
[ -n "$VERSION" ] || fail "no __version__ in backend/tt_robotics/__init__.py at $REF"
TAG="${TAG:-v$VERSION}"
if [ "$NOTAG" = 0 ] && git -C "$REPO" rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
  [ "$FORCE" = 1 ] || fail "tag $TAG already exists ($(git -C "$REPO" rev-parse --short "$TAG^{commit}"))" \
    "move it (only if it was never pushed): deploy/release.sh --force" "or bump __version__ for a new release"
fi
step "base $REF $(git -C "$REPO" rev-parse --short "$BASE"), version $VERSION, tag $TAG"

SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/tt-robotics-release.XXXXXX")"
WT="$SCRATCH/tree"
cleanup() { git -C "$REPO" worktree remove --force "$WT" >/dev/null 2>&1 || true; rm -rf "$SCRATCH"; }
trap cleanup EXIT
git -C "$REPO" worktree add -q --detach "$WT" "$BASE"

LOG="$SCRATCH/web-build.log"
if ! (cd "$WT/web" && npm ci --no-audit --no-fund && npm run build) >"$LOG" 2>&1; then
  tail -20 "$LOG" >&2
  fail "the web build failed" "run it by hand: cd web && npm ci && npm run build"
fi
[ -f "$WT/web/dist/index.html" ] || fail "the web build wrote no web/dist/index.html"
step "web UI built with Node $(node --version) ($(du -sh "$WT/web/dist" | cut -f1))"

git -C "$WT" add -f web/dist
git -C "$WT" commit -q -m "Release $TAG with the built web UI" -m "Built from $(git -C "$REPO" rev-parse --short "$BASE") with Node $(node --version) (npm ci && npm run build).
web/dist is added on this release commit only; main keeps ignoring it, and
\`uv tool install git+...@<this sha>\` builds a wheel that serves the UI
without Node (DECISIONS 15)."
SHA="$(git -C "$WT" rev-parse HEAD)"
step "release commit $SHA"

(cd "$WT" && uv build --wheel -q -o "$SCRATCH/wheel") >/dev/null 2>&1 || fail "the wheel does not build from the release commit"
WHEEL="$(ls "$SCRATCH"/wheel/tt_robotics-*.whl)"
python3 -I - "$WHEEL" <<'EOF' || fail "the wheel lacks the UI, recipes or vision context"
import sys, zipfile
names = set(zipfile.ZipFile(sys.argv[1]).namelist())
missing = [n for n in ("tt_robotics/_web/index.html", "tt_robotics/_recipes/default.toml", "tt_robotics/_vision/build.sh") if n not in names]
sys.exit(f"missing: {missing}" if missing else 0)
EOF
step "wheel $(basename "$WHEEL") builds from it with the UI inside"

if [ "$NOTAG" = 1 ]; then
  echo "release commit $SHA (not tagged; it is kept only while something refers to it)" >&2
else
  git -C "$REPO" tag -a $([ "$FORCE" = 1 ] && echo -f) "$TAG" "$SHA" -m "TT-Robotics $VERSION (web UI built from $(git -C "$REPO" rev-parse --short "$BASE"))" >/dev/null
  step "tag $TAG -> $(git -C "$REPO" rev-parse --short "$TAG^{commit}") (local; never pushed)"
fi
echo "$SHA"
