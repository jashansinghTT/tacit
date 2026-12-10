#!/usr/bin/env bash
# DEVSTACK-679 / v3 D29: what needs no cold stop, on the live box: `bash -l 679-noncold.sh > 679-noncold.txt 2>&1`.
# A scratch home (its own state.json and app; the live home ~/.tacit is never written), with the MediaPipe models and
# the sample videos copied in so `up` fetches nothing. The reference stack's three groups run already (served before,
# under their old container names) and are reused; GR00T's chip 3 is policy's X-VLA, so the optional group is noted.
# Starts one scratch app (8711 or the next free port) and stops it; starts and stops no model.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$(mktemp -d /tmp/core-679-home.XXXX)"
mkdir -p "$TT_ROBOTICS_HOME/data/models"
cp ~/tacit/data/models/*.task "$TT_ROBOTICS_HOME/data/models/"
cp -r ~/.tacit/data/samples "$TT_ROBOTICS_HOME/data/samples"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# 679 non-cold pass, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD), home $TT_ROBOTICS_HOME"
step 'tt-robotics demo up --help | sed -n "1,12p"'
step 'docker ps --format "{{.Names}}" | grep tt-model; tt-robotics status --stack reference 2>&1 | tail -4'
# up reuses what runs; GR00T (optional) is noted; only the app starts
step 'time tt-robotics demo up'
step 'python3 -c "import json; st=json.load(open(\"$TT_ROBOTICS_HOME/run/state.json\")); print({n: (g[\"container\"], g[\"started_by_tt_robotics\"]) for n, g in st[\"groups\"].items()}, st[\"app\"].get(\"started_by_tt_robotics\"))"'
# 679.3: running up again does not start a second copy
step 'tt-robotics demo up --json'
step 'tt-robotics demo status | head -8'
# down stops what up started (the scratch app) and leaves the models it reused
step 'tt-robotics demo down --json'
step 'docker ps --format "{{.Names}}" | grep tt-model'
echo; echo "# done $(date -u)"
