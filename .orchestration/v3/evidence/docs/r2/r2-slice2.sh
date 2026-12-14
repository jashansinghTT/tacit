#!/usr/bin/env bash
# docs: the first screen after onboard slice 2 (main 6a25f22), installed home and a checkout's home. Read-only.
set -u
# D48: everything below goes through scrub.py: <box> for the host name and every address of this box.
if [ -z "${_SCRUBBED:-}" ]; then
  _SCRUBBED=1 bash -l "$0" "$@" 2>&1 | python3 -I "$(dirname "$(readlink -f "$0")")/scrub.py"; exit "${PIPESTATUS[0]}"
fi
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-docs/.venv/bin/tt-robotics"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# $(date -u), $(tt robotics --version)"
step 'TT_ROBOTICS_HOME=$HOME/.tt-robotics tt robotics'
step 'tt robotics | sed -n "1,2p;/^Web app/,/^$/p"'
step 'tt robotics --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"old_home\"], d[\"commands\"])"'
