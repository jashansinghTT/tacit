#!/usr/bin/env bash
# docs walkthrough 1 (first steps), read-only part: run with `bash -l w1-read.sh > w1-read.txt 2>&1`.
# Only the documented commands, through the team's tt (`tt robotics ...`), in a fresh home (a new user's ~/.tt-robotics
# would be empty; this box's ~/.tacit from v2 would otherwise print a one-line notice). Chips: train's window is on,
# so nothing here serves, stops or deploys; X-VLA on chip 3 (:20000) is queried read-only (lead, 21:36Z).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# walkthrough 1 read-only steps, $(date -u), $(hostname)"
step 'command -v tt; tt --version; tt robotics --version'
step 'time tt robotics list'
step 'tt robotics list --cached'
step 'tt robotics list --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(json.dumps(d[\"models\"][0], indent=1)); print(d[\"catalog\"])"'
step 'tt robotics status'
step 'tt robotics spec'
step 'tt robotics spec xvla-base-p150'
step 'tt robotics spec http://127.0.0.1:20000 --json'
step 'tt robotics check'
step 'tt robotics check xvla-base-p150 --print'
step 'tt robotics check xvla-base-p150 --record /tmp/docs-xvla-rec && ls /tmp/docs-xvla-rec && tt robotics spec --recorded /tmp/docs-xvla-rec | head -5'
