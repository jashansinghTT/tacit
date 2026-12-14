#!/usr/bin/env bash
# One step of core's round-2 human pass, from a plain login shell: the team's tt added to PATH, no TT_ROBOTICS_* or
# TACIT_* variable unless the command line sets one. $WT is v3/core's CLI (a checkout). Usage: step.sh "<command>"
exec bash -lc '
export PATH="$HOME/.local/share/tt-robotics-v3/bin:$PATH"
WT=$HOME/tacit-wt/v3-core/.venv/bin
cd /tmp
echo "### $(date -u +%H:%M:%SZ)  \$ $1"
echo "(env: $(env | grep -cE "^(TT_ROBOTICS|TACIT)_") TT_ROBOTICS_/TACIT_ variables)"
eval "$1"
echo "[exit $?]  $(date -u +%H:%M:%SZ)"
echo
' _ "$1"
