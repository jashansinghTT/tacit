#!/usr/bin/env bash
# docs demo.md: `ui` starts the app in this (docs) home on the docs port (CONTRACT 7: 8770) and prints its address;
# `demo down --keep-models` stops only that app (this home served no model). No chip, no model touched.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'tt robotics ui --port 8770'
step 'tt robotics ui --json'
step 'curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8770/; curl -s http://127.0.0.1:8770/api/robotics/status | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d[\"models\"]), \"rows\", d[\"command\"])"'
step 'tt robotics demo open'
step 'tt robotics demo down --keep-models'
step 'curl -s -m 3 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8770/ || echo "nothing on :8770"'
