#!/usr/bin/env bash
# docs demo.md, read-only in the demo stack's home (core's; nothing starts or stops): status, open, recipes.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/demo-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'tt robotics demo status'
step 'tt robotics demo open'
step 'tt robotics demo recipes'
step 'tt robotics demo --help'
