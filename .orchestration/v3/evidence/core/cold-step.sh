#!/usr/bin/env bash
# One step of core's cold cycle (v3 D30), in a fresh login shell, appended to cold-cycle.txt:
#   bash -l cold-step.sh '<command>'
# tt-robotics is the v3/core branch's (worktree venv); the demo stack's home is $H below (persistent).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/demo-home"
OUT=~/tacit/.orchestration/v3/evidence/core/cold-cycle.txt
{
  echo; echo "\$ $*"
  echo "# start $(date -u +%H:%M:%SZ)  (branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD))"
  t0=$(date +%s)
  eval "$@"; rc=$?
  echo "[exit $rc] # end $(date -u +%H:%M:%SZ), $(( $(date +%s) - t0 )) s"
} 2>&1 | tee -a "$OUT"
