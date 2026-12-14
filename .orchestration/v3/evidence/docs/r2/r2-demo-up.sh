#!/usr/bin/env bash
# docs: the demo up quote for demo.md (lead 19:43Z/19:52Z, D47). Guard: demo status first; demo up runs only if the
# three reference groups (vision, speech, llm) are ready, so it starts nothing on chips 0-2. Through the team's tt with
# main's build and the installed home.
set -u
# D48: everything below goes through scrub.py: <box> for the host name and every address of this box.
if [ -z "${_SCRUBBED:-}" ]; then
  _SCRUBBED=1 bash -l "$0" "$@" 2>&1 | python3 -I "$(dirname "$(readlink -f "$0")")/scrub.py"; exit "${PIPESTATUS[0]}"
fi
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120
if [ -z "${WALK_PLAIN:-}" ]; then   # WALK_PLAIN=1: the rebuilt team tt as installed, no variable (D47)
  export TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-docs/.venv/bin/tt-robotics" TT_ROBOTICS_HOME="$HOME/.tt-robotics"
fi
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# $(date -u), $(tt robotics --version); TT_ROBOTICS_ vars: $(env | grep -c '^TT_ROBOTICS_'); SSH_CONNECTION set: $([ -n "${SSH_CONNECTION:-}" ] && echo yes || echo no)"
step 'docker ps --format "{{.Names}}\t{{.Status}}" | sort > /tmp/docs-up-ps1; cat /tmp/docs-up-ps1 | grep tt-model'
step 'tt robotics demo status'
ok=$(tt robotics demo status --json | python3 -c "
import json,sys; d=json.load(sys.stdin); g={x['name']: x['state'] for x in d['groups']}
print('yes' if all(g.get(n) == 'ready' for n in ('vision','speech','llm')) else 'no: ' + str(g))")
echo; echo "# guard: all three reference groups ready: $ok"
if [ "$ok" != yes ]; then echo "# guard failed: demo up NOT run"; exit 3; fi
step 'tt robotics demo up'
step 'docker ps --format "{{.Names}}\t{{.Status}}" | sort > /tmp/docs-up-ps2; diff <(cut -f1 /tmp/docs-up-ps1) <(cut -f1 /tmp/docs-up-ps2) && echo "containers unchanged"'
step 'tt robotics demo status | sed -n 1,4p'
