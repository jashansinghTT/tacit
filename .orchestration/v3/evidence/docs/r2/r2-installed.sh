#!/usr/bin/env bash
# docs round 2 (U7), as an installed user: the new outputs from a plain login shell, no TT_ROBOTICS_* variable, through the team's tt with
# main's build (TT_TOOL_BIN_TT_ROBOTICS, lead 19:32Z). Read-only: preflight checks only as --dry-run (they never start
# tt serve), no stop, no demo up/down, no ui --replace. `bash -l r2-read.sh > r2-read.txt 2>&1`.
set -u
# D48: everything below goes through scrub.py: <box> for the host name and every address of this box.
if [ -z "${_SCRUBBED:-}" ]; then
  _SCRUBBED=1 bash -l "$0" "$@" 2>&1 | python3 -I "$(dirname "$(readlink -f "$0")")/scrub.py"; exit "${PIPESTATUS[0]}"
fi
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-docs/.venv/bin/tt-robotics"
# An installed tt robotics uses ~/.tt-robotics; this checkout build would use the checkout. Set to that default so the
# output is an installed user's, until the end-of-round rebuild of the team's tt (then re-run with nothing set).
export TT_ROBOTICS_HOME="$HOME/.tt-robotics"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# r2 read-only, $(date -u), $(tt robotics --version); TT_ROBOTICS_ vars: $(env | grep -c '^TT_ROBOTICS_HOME='); SSH_CONNECTION set: $([ -n "${SSH_CONNECTION:-}" ] && echo yes || echo no)"
step 'tt robotics'
step 'tt robotics --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print(d.get(\"app\")); print(d.get(\"try\"))"'
step 'tt robotics home'
step 'tt robotics home migrate --dry-run'
step 'tt robotics status'
step 'tt robotics demo status'
step 'tt robotics demo open'
step 'tt robotics ui'
step 'tt robotics serve changh95/xvla-base-p150 --device-id 3 --dry-run'
step 'tt robotics serve changh95/xvla-base-p150 --dry-run'
step 'tt robotics serve changh95/GR00T-N1.6-3B-p150 --dry-run'
step 'tt robotics demo ingest --help | head -12'
step 'tt robotics demo --help | sed -n "1,40p"'
