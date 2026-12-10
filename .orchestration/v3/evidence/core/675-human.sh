#!/usr/bin/env bash
# DEVSTACK-675 human pass (core slice 1): run with `bash -l 675-human.sh > 675-human.txt 2>&1`.
# Pre-merge, `tt-robotics` is the v3/core branch's (its worktree venv); the forwarder (`tt robotics …`) installs
# TT-Robotics from main, so the forwarder pass is the lead's after merge. `TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=…`
# below is exactly what the forwarder sets (CONTRACT 1), to show the wording a `tt robotics` user sees.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$(mktemp -d /tmp/core-675-home.XXXX)"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# 675 human pass, $(date -u), $(hostname), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD) + worktree"
step 'which tt-robotics tt; tt --version'
step 'tt-robotics --version'
# 675.1 the group and its subcommands, in developer order; hidden old names
step 'tt-robotics --help'
step 'TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt) tt-robotics --help | head -8'
step 'tt-robotics demo --help'
# 675.2 / 675.3 the list on this box: GR00T and X-VLA, perception marked, nothing else; verified vs unverified
step 'time tt-robotics list'
step 'tt-robotics list'                          # second run: from the 10-minute copy
step 'tt-robotics list --cached'
step 'tt-robotics list --all'
step 'TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt) tt-robotics list 2>&1 | tail -3'
step 'tt-robotics list --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"catalog\"]); [print(m[\"id\"], m[\"role\"], m[\"verified\"], m[\"cached\"], m[\"command\"]) for m in d[\"models\"]]"'
# 675.4 the same data as tt model list for the same model (tt asked for this device, as list does)
step 'tt model list --hw p300x2 --include-unverified --json > /tmp/core-675-tt.json; tt-robotics list --json > /tmp/core-675-ours.json; python3 - <<EOF
import json
tt = json.load(open("/tmp/core-675-tt.json"))["models"]; ours = json.load(open("/tmp/core-675-ours.json"))["models"]
bad = 0
for m in ours:
    rows = [r for r in tt if r["name"] == m["id"]]
    same = bool(rows) and m["verified"] == any(r["verified"] for r in rows) and m["cached"] == any(r["cached"] for r in rows) \
        and m["hardware"] == rows[0]["hardware"]
    bad += not same
    print(("same" if same else "DIFFERENT"), m["id"], "tt rows:", [(r["source"], r["verified"], r["cached"], r["hardware"]) for r in rows])
print("models compared:", len(ours), "different:", bad)
EOF'
# the old top-level names: one line on stderr, none with --json
step 'tt-robotics recipes | head -2'
step 'tt-robotics recipes --json | head -2'
step 'tt-robotics logs gr00t'
# ui: the running reference app (its home ~/.tacit) is found, nothing is started
step 'TT_ROBOTICS_HOME=~/.tacit tt-robotics ui'
# ui in a fresh home: starts the app, prints the URL; demo down stops it
step 'tt-robotics ui --json'
step 'URL=$(python3 -c "import json; print(json.load(open(\"$TT_ROBOTICS_HOME/run/app.json\"))[\"url\"])"); curl -sS $URL/api/health; echo; curl -sS "$URL/api/robotics/models" | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d[\"models\"]), \"models from the API;\", d[\"catalog\"][\"command\"])"'
step 'tt-robotics ui'                            # second time: already running
step 'tt-robotics demo down'
step 'tt-robotics demo status | head -4'
echo; echo "# done $(date -u)"
