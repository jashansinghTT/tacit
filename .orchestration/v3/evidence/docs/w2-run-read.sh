#!/usr/bin/env bash
# docs walkthrough run.md (status, logs), read-only: `bash -l w2-run-read.sh > w2-run-read.txt 2>&1`. No stop here.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# run.md read-only steps, $(date -u)"
step 'tt robotics status'
step 'tt robotics status --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print(json.dumps(d[\"models\"][0], indent=1)); print(d[\"free_chips\"], d[\"app\"])"'
step 'tt robotics logs xvla-base-p150 --tail 8'
step 'tt robotics logs whisper --tail 5'
step 'tt robotics logs xvla-base-p150 --tail 3 --json'
step 'tt robotics logs nothing-by-this-name --tail 3'
