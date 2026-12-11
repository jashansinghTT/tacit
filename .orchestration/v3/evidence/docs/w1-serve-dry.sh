#!/usr/bin/env bash
# docs first-steps.md step 2: `serve --dry-run` (tt serve's plan; nothing starts, no chip is opened), docker ps before
# and after. The real serve needs the lead's chip-3 slot. `bash -l w1-serve-dry.sh > w1-serve-dry.txt 2>&1`.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'docker ps --format "{{.Names}}" | sort > /tmp/docs-ps1.txt; wc -l < /tmp/docs-ps1.txt'
step 'tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000 --dry-run'
step 'tt robotics serve changh95/meteor-p150 --dry-run --json < /dev/null | head -c 600; echo'
step 'docker ps --format "{{.Names}}" | sort > /tmp/docs-ps2.txt; diff /tmp/docs-ps1.txt /tmp/docs-ps2.txt && echo "same containers before and after"'
