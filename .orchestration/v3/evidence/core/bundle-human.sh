#!/usr/bin/env bash
# Status rows carry `bundle`; GET /stacks has ui's keys. Read-only: starts and stops nothing.
# `bash -l bundle-human.sh > bundle-human.txt 2>&1`. tt-robotics is the v3/core branch's (worktree venv).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$(mktemp -d /tmp/core-bundle-home.XXXX)"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# bundle / stacks-shape pass, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD)"
step 'tt-robotics status --json | python3 -c "import json,sys; d=json.load(sys.stdin); [print(f\"{m[\"name\"]:<16} {m[\"model\"]:<44} bundle={m[\"bundle\"]}\") for m in d[\"models\"]]"'
step 'python3 -c "from fastapi.testclient import TestClient; from tt_robotics.app import app; import json; d=TestClient(app).get(\"/api/robotics/stacks\").json(); ui={\"name\",\"path\",\"description\",\"instances\",\"state\",\"commands\"}; [print(s[\"name\"], s[\"state\"], \"ui keys present:\", ui <= set(s), \"| instance keys:\", sorted(s[\"instances\"][0]), \"| commands:\", sorted(s[\"commands\"])) for s in d[\"stacks\"]]"'
echo; echo "# done $(date -u)"
