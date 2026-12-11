#!/usr/bin/env bash
# docs stacks.md, read-only (status only; serve/stop --stack are quoted from core's cold-cycle.txt, lead 21:36Z).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'tt robotics status --stack reference'
step 'tt robotics status --stack policy-perception'
step 'tt robotics status --stack reference --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); [print({k: i.get(k) for k in (\"name\",\"model\",\"chips\",\"port\",\"state\",\"container\",\"why\",\"started_by_stack\")}) for i in d[\"instances\"]]"'
