#!/usr/bin/env bash
# docs round 2 (U7): every command the changed walkthroughs show, from a plain login shell, read-only, through the team's
# tt. Until the end-of-round rebuild: main's build via TT_TOOL_BIN_TT_ROBOTICS and TT_ROBOTICS_HOME at the installed
# default (WALK_PLAIN=1 sets neither, for the re-run after the rebuild). Never stop/serve (non-dry)/demo up/down/--replace.
set -u
# D48: everything below goes through scrub.py: <box> for the host name and every address of this box.
if [ -z "${_SCRUBBED:-}" ]; then
  _SCRUBBED=1 bash -l "$0" "$@" 2>&1 | python3 -I "$(dirname "$(readlink -f "$0")")/scrub.py"; exit "${PIPESTATUS[0]}"
fi
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120
if [ -z "${WALK_PLAIN:-}" ]; then
  export TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-docs/.venv/bin/tt-robotics" TT_ROBOTICS_HOME="$HOME/.tt-robotics"
fi
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# r2 walk, $(date -u), $(tt robotics --version); TT_ROBOTICS_ vars: $(env | grep -c '^TT_ROBOTICS_'); SSH_CONNECTION set: $([ -n "${SSH_CONNECTION:-}" ] && echo yes || echo no)"
echo "## README quick start, GUIDE 'Start here', first-steps step 0"
step 'tt robotics'
step 'env -u SSH_CONNECTION tt robotics | sed -n "/^Web app/,/^$/p"'
step 'tt robotics --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d))"'
echo "## first-steps step 2"
step 'tt robotics status | tail -2'
step 'tt robotics serve changh95/xvla-base-p150 --device-id 3'
step 'tt robotics serve changh95/xvla-base-p150 --dry-run'
echo "## demo.md: open it, the home, see what it runs"
step 'tt robotics demo open'
step 'env -u SSH_CONNECTION tt robotics demo open'
step 'tt robotics ui'
step 'tt robotics home'
step 'tt robotics home migrate --dry-run'
step 'tt robotics demo status'
step 'tt robotics demo ingest --help | sed -n 2,4p; tt robotics demo run --help | grep -- --preset'
step 'docker ps --format "{{.Names}}" | sort'
