#!/usr/bin/env bash
# DEVSTACK-677 human pass (status, stop, logs): `bash -l 677-human.sh > 677-human.txt 2>&1`. Stops nothing: the
# refusals of `stop` are shown, a real stop is covered by tests (and by step 6's stack pass). One ordinary TTS request
# to the reference stack's S2 Pro shows `busy` while it runs. tt-robotics is the v3/core branch's (worktree venv).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=170
export TT_ROBOTICS_HOME="$(mktemp -d /tmp/core-677-home.XXXX)"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# 677 human pass, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD) + worktree"
step 'tt-robotics status --help'
step 'tt-robotics ui >/dev/null'          # this home's reference app, so status has one to report
# 677.1: a policy (X-VLA, chip 3) and the perception stack (vision co-host, chip 0) running: one row per model
step 'time tt-robotics status'
step 'TT_ROBOTICS_FRONTEND=tt tt-robotics status 2>&1 >/dev/null'
step 'docker ps --format "{{.Names}} {{.Ports}}" | grep tt-model | cut -c1-160; for c in $(docker ps --format "{{.Names}}" | grep tt-model); do echo "$c $(docker inspect $c --format "{{range .HostConfig.Devices}}{{.PathOnHost}} {{end}}")"; done'
# 677.2: the same data as JSON
step 'tt-robotics status --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print(d[\"app\"]); print(\"free\", d[\"free_chips\"]); [print(m) for m in d[\"models\"][-2:]]"'
# 677.4: a long request on a co-host member while status runs
step 'TEXT="A robot learns a task by watching a person do it. Then it practises in simulation."; (curl -sS -m 300 -o /tmp/core-677-tts.wav -w "tts: HTTP %{http_code} in %{time_total} s\n" -H "content-type: application/json" -d "{\"text\": \"$TEXT\", \"format\": \"wav\"}" http://127.0.0.1:21011/v1/tts &) ; for i in $(seq 1 90); do sleep 1; H=$(tt-robotics status --json | python3 -c "import json,sys; d={m[\"name\"]: m for m in json.load(sys.stdin)[\"models\"]}; s=d[\"s2pro\"]; print(s[\"health\"], \"-\", s[\"why\"], \"| whisper\", d[\"whisper\"][\"health\"])"); echo "$(date -u +%H:%M:%S) s2pro $H"; [ $i -gt 2 ] && [ "${H%% *}" = ready ] && break; done; sleep 1; ls -la /tmp/core-677-tts.wav'
step 'tt-robotics status 2>&1 | grep -E "^(NAME|whisper|s2pro|music3)"'
# logs: a model's container log, a co-host member's (its co-host's), as JSON
step 'tt-robotics logs xvla-base-p150 --tail 5'
step 'tt-robotics logs hamer --tail 3'
step 'tt-robotics logs speech --json --tail 2'
# stop: refusals only (nothing is stopped in this pass)
step 'tt-robotics stop whisper'
step 'tt-robotics stop gr00t'
# the API
step 'URL=$(python3 -c "import json; print(json.load(open(\"$TT_ROBOTICS_HOME/run/app.json\"))[\"url\"])"); curl -sS $URL/api/robotics/status | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d[\"models\"]), \"rows;\", [(m[\"name\"], m[\"health\"]) for m in d[\"models\"]], d[\"command\"])"; curl -sS "$URL/api/robotics/logs/hamer?tail=2"; echo; for body in "{\"name\": \"whisper\"}" "{\"name\": \"gr00t\"}" "{}"; do echo "POST /stop $body"; curl -sS -X POST -H "content-type: application/json" -d "$body" $URL/api/robotics/stop; echo; done'
step 'tt-robotics demo down'
echo; echo "# done $(date -u)"
