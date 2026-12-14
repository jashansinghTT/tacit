#!/usr/bin/env bash
# Create a v3 card's worktree (if missing) and give it the ECC skills the team uses, as untracked
# project skills (.claude/skills/<name>, excluded from git). Idempotent.
#   setup-worktree.sh <card>
set -euo pipefail
card="${1:?usage: setup-worktree.sh <card>}"
ROOT="$HOME/tacit"
ECC="$ROOT/.tools/ref/ecc/skills"
SKILLS=(team-agent-orchestration verification-loop browser-qa e2e-testing contract-first python-testing accessibility api-design)
case "$card" in
  lead) wt="$ROOT"; repo="$ROOT" ;;
  cli)  wt="$HOME/tt-cli-wt/robotics"; repo="$HOME/tt-cli"
        if [ ! -d "$wt" ]; then
          git -C "$repo" fetch -q origin
          git -C "$repo" worktree add -b jashan/tt-robotics "$wt" origin/main
        fi ;;
  *)    wt="$HOME/tacit-wt/v3-$card"; repo="$ROOT"
        [ -d "$wt" ] || git -C "$repo" worktree add -b "v3/$card" "$wt" main ;;
esac
mkdir -p "$wt/.claude/skills"
exclude="$(git -C "$wt" rev-parse --git-common-dir)/info/exclude"
mkdir -p "$(dirname "$exclude")"
for s in "${SKILLS[@]}"; do
  [ -f "$ECC/$s/SKILL.md" ] || { echo "missing ECC skill $s" >&2; exit 1; }
  rm -rf "$wt/.claude/skills/$s"
  cp -r "$ECC/$s" "$wt/.claude/skills/$s"
  grep -qxF "/.claude/skills/$s/" "$exclude" 2>/dev/null || echo "/.claude/skills/$s/" >> "$exclude"
done
echo "$card: worktree $wt ($(git -C "$wt" rev-parse --abbrev-ref HEAD) @ $(git -C "$wt" rev-parse --short HEAD)); skills: ${SKILLS[*]}"
