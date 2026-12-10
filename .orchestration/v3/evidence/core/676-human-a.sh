#!/usr/bin/env bash
# DEVSTACK-676 human pass, part A (nothing is launched): `bash -l 676-human-a.sh > 676-human-a.txt 2>&1`.
# tt-robotics is the v3/core branch's (worktree venv); TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=… is what the forwarder sets.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$(mktemp -d /tmp/core-676-home.XXXX)"
echo "$TT_ROBOTICS_HOME" > /tmp/core-676-home
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
SPEECH=jashansinghTT/cohost-speech-blackhole
GR00T=changh95/GR00T-N1.6-3B-p150

echo "# 676 human pass A, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD)"
step 'tt-robotics --version; tt --version'
step 'tt-robotics serve --help'
step 'tt-robotics list >/dev/null 2>&1; tt-robotics list 2>/dev/null | grep -E "MODEL|GR00T-N1.6|speech"'
# 676.4 / 676.5: --dry-run is tt's plan, the same tt-model command as `tt serve` for the same input
step 'tt-robotics serve $GR00T --device-id 3 --dry-run > /tmp/core-676-ours.txt 2>&1; tt serve $GR00T --device-id 3 --dry-run > /tmp/core-676-tt.txt 2>&1; cat /tmp/core-676-ours.txt; diff <(grep -v "Running:" /tmp/core-676-ours.txt) /tmp/core-676-tt.txt && echo "SAME as tt serve"'
step 'tt-robotics serve $GR00T --device-id 3 --dry-run --offline 2>&1 | tail -3'
step 'tt-robotics serve $GR00T --device-id 3 --dry-run --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"], d[\"dry_run\"], d[\"command\"]); print(d[\"plan\"].get(\"command\") or d[\"plan\"])"'
# 676.3: an unverified bundle asks; declining serves nothing (in a terminal: script gives tt a pty)
step 'printf "n\n" | script -qec "tt-robotics serve $SPEECH --device-id 1 --port 21010 --profile p150" /dev/null | tail -12'
step 'tt model ps --json --no-probe | python3 -c "import json,sys; [print(s[\"name\"], s[\"container\"], s[\"status\"], \"up\", s[\"uptime_s\"], \"s\") for s in json.load(sys.stdin)[\"served\"]]"'
# without a terminal (or with --json) tt refuses and says --yes
step 'tt-robotics serve $SPEECH --device-id 1 --port 21010 --profile p150 --json < /dev/null'
# the API refuses before starting anything
step 'tt-robotics ui --json >/dev/null; URL=$(python3 -c "import json; print(json.load(open(\"$TT_ROBOTICS_HOME/run/app.json\"))[\"url\"])"); echo $URL > /tmp/core-676-url; for body in "{\"model\": \"$SPEECH\"}" "{\"model\": \"$SPEECH\", \"yes\": true}" "{\"model\": \"someone/not-a-robot\"}" "{}"; do echo "POST $body"; curl -sS -X POST -H "content-type: application/json" -d "$body" $URL/api/robotics/serve; echo; done'
echo; echo "# done $(date -u)"
