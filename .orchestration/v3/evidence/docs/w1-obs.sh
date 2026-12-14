#!/usr/bin/env bash
# docs walkthrough 1, your own observation: run with `bash -l w1-obs.sh > w1-obs.txt 2>&1` (read-only, X-VLA :20000).
set -u
cd /tmp/docs-obs
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'python3 -c "import json; d=json.load(open(\"obs.json\")); print({k: (sorted(v) if isinstance(v, dict) else v) for k, v in d.items()})"'
step 'tt robotics check xvla-base-p150 --observation obs.json'
step 'tt robotics check xvla-base-p150 --observation obs-wrong.json'
step 'tt robotics check xvla-base-p150 --observation obs-wrong.json --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"], d[\"sent\"]); [print(e) for e in d[\"errors\"]]"'
