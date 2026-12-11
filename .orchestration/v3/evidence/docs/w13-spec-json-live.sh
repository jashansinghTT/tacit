#!/usr/bin/env bash
# docs datasets.md: save a served policy's spec and validate against it (read-only GET /info of X-VLA on chip 3, after
# ui's window ended 22:47Z). `bash -l w13-spec-json-live.sh > w13-spec-json-live.txt 2>&1`.
set -u
cd /tmp/docs-data
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# $(date -u), $(tt robotics --version)"
step 'tt robotics spec xvla-base-p150 --json > xvla-spec.json; python3 -c "import json; d=json.load(open(\"xvla-spec.json\")); print(d[\"name\"], d[\"url\"], d[\"contract\"], d[\"horizon\"])"'
step 'tt robotics dataset validate svla_so101_pickplace --spec xvla-spec.json'
