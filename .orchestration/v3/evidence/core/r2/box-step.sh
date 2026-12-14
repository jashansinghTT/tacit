#!/usr/bin/env bash
# One step of core's round-2 box move, from a plain login shell with only the team's tt added to PATH and no
# TT_ROBOTICS_* variable (unless the step sets one on its command line). Usage: box-step.sh "<command>"
exec bash -lc '
export PATH="$HOME/.local/share/tt-robotics-v3/bin:$PATH"
WT=$HOME/tacit-wt/v3-core/.venv/bin
echo "### $(date -u +%H:%M:%SZ)  \$ $1"
echo "(env: $(env | grep -cE "^(TT_ROBOTICS|TACIT)_") TT_ROBOTICS_/TACIT_ variables)"
eval "$1"
echo "[exit $?]  $(date -u +%H:%M:%SZ)"
echo
' _ "$1"
