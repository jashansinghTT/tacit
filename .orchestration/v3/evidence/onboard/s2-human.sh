#!/usr/bin/env bash
# onboard slice 2 human pass (U4, U5 after core's one home, v3 D38/D40/D41/D44), from a plain login shell:
#   bash -l s2-human.sh > s2-human.txt 2>&1
# No TT_ROBOTICS_* variable. The team's tt runs the v3/onboard branch through tt's own tool override
# (TT_TOOL_BIN_TT_ROBOTICS). A checkout's home is the checkout, so the app on :8710 (the release, ~/.tt-robotics)
# is "another home's" here; for an installed tt robotics it is this home's. Nothing is served or stopped: demo up
# runs only when every reference member is ready (then it only says "already running").
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-onboard/.venv/bin/tt-robotics" COLUMNS=150
S="$HOME/.tt-robotics/data/samples"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# slice 2 human pass, $(date -u), v3/onboard $(git -C ~/tacit-wt/v3-onboard rev-parse --short HEAD)"
echo "# TT_ROBOTICS_* variables set: $(env | grep -c '^TT_ROBOTICS_')"
echo "# SSH_CONNECTION set: $([ -n "${SSH_CONNECTION:-}" ] && echo yes || echo no)"

# U4: the first screen finds the app on :8710 (core's detection) and shows the ssh line over SSH, none without
step 'time tt robotics'
step 'env -u SSH_CONNECTION tt robotics | sed -n "/Web app/,/^\$/p"'
step 'tt robotics --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(\"app:\", d[\"app\"]); print(\"ssh:\", d[\"ssh\"]); print(\"old_home:\", d[\"old_home\"]); print(\"commands:\", d[\"commands\"])"'
# ui and demo up end with the same address line, and start nothing beside the app that answers
step 'tt robotics ui'
step 'env -u SSH_CONNECTION tt robotics ui'
READY=$(tt robotics status --json | python3 -c "import json,sys; m=[r for r in json.load(sys.stdin)['models'] if r['stack']=='reference']; print('yes' if m and all(r['health']=='ready' for r in m) else 'no')")
echo; echo "# every reference member ready: $READY"
if [ "$READY" = yes ]; then step 'tt robotics demo up'; else echo "# demo up skipped: not every reference member is ready"; fi
step 'curl -s -m 2 http://127.0.0.1:8710/api/health; echo; for p in $(seq 8711 8729); do curl -s -m 1 -o /dev/null -w "%{http_code} $p\n" http://127.0.0.1:$p/api/health; done | grep -v "^000" || echo "no other app on 8711-8729"'
# U5: the short verbs on the app a person reaches, with no variable
step 'time tt robotics demo ingest "$S/vase.mp4" --title "QA onboard: vase r2 (demo ingest)" --expert "Onboard QA" --consent 2>&1 | tail -6'
SID=$(curl -s "http://127.0.0.1:8710/api/skills?include_test=1" | python3 -c "import json,sys; print(next(s['id'] for s in json.load(sys.stdin) if s['title'] == 'QA onboard: vase r2 (demo ingest)'))")
echo "# skill: $SID"
step "time tt robotics demo run $SID --preset quick 2>&1 | tail -8"
step 'tt robotics demo open'
echo
echo "# done $(date -u)"
