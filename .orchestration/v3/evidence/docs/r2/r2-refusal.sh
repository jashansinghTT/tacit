#!/usr/bin/env bash
# docs first-steps step 2: serve's preflight refusing a held chip, for real (lead 19:35Z: no window needed, it refuses
# before anything starts). Through the team's tt with main's build; docker ps before and after.
set -u
# D48: everything below goes through scrub.py: <box> for the host name and every address of this box.
if [ -z "${_SCRUBBED:-}" ]; then
  _SCRUBBED=1 bash -l "$0" "$@" 2>&1 | python3 -I "$(dirname "$(readlink -f "$0")")/scrub.py"; exit "${PIPESTATUS[0]}"
fi
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-docs/.venv/bin/tt-robotics" TT_ROBOTICS_HOME="$HOME/.tt-robotics"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'docker ps --format "{{.Names}}" | sort > /tmp/docs-r2-ps1; tt robotics status | grep -E "^xvla|Free chips"'
step 'tt robotics serve changh95/xvla-base-p150 --device-id 3'
step 'docker ps --format "{{.Names}}" | sort > /tmp/docs-r2-ps2; diff /tmp/docs-r2-ps1 /tmp/docs-r2-ps2 && echo "docker unchanged"'
