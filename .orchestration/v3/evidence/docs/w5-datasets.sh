#!/usr/bin/env bash
# docs datasets.md + finetune.md: `bash -l w5-datasets.sh > w5-datasets.txt 2>&1`. CPU only; the served X-VLA is read
# (GET /info) for the --model step. Datasets: copies of data's Hub/GitHub downloads (lerobot/svla_so101_pickplace,
# Isaac-GR00T demo_data/droid_sample) in /tmp/docs-data; GR00T N1.7's spec from the repository's recording.
set -u
cd /tmp/docs-data
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
ln -sfn ~/tacit-wt/v3-docs/tests tests   # the repository's recordings, as from a checkout

step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'tt robotics dataset validate svla_so101_pickplace'
step 'tt robotics dataset validate droid_sample --spec tests/fixtures/policy/GR00T-N1.7-3B-p150'
step 'tt robotics dataset validate droid_sample --spec tests/fixtures/policy/GR00T-N1.7-3B-p150 --map images.exterior_image_1_left=observation.images.exterior_1_left,images.wrist_image_left=observation.images.wrist_left'
step 'time tt robotics dataset convert droid_sample droid-bag --to mcap'
step 'ls droid-bag | head'
step 'tt robotics dataset validate droid-bag --spec tests/fixtures/policy/GR00T-N1.7-3B-p150 --map images.exterior_image_1_left=/observation/images/exterior_1_left/compressed,images.wrist_image_left=/observation/images/wrist_left/compressed'
step 'time tt robotics dataset convert droid-bag droid-v21 --to lerobot-v21'
step 'tt robotics dataset validate droid-v21 --spec tests/fixtures/policy/GR00T-N1.7-3B-p150 --map images.exterior_image_1_left=observation.images.exterior_1_left,images.wrist_image_left=observation.images.wrist_left --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"], d[\"dataset\"][\"summary\"]); print(d[\"policy\"]); [print(f[\"field\"], f[\"ok\"], f[\"found\"]) for f in d[\"fields\"]]"'
step 'time tt robotics dataset convert svla_so101_pickplace --to mcap'
step 'tt robotics finetune --list'
step 'tt robotics finetune changh95/GR00T-N1.6-3B-p150 --dataset droid-v21'
step 'tt robotics finetune changh95/GR00T-N1.6-3B-p150 --dataset droid-v21 --chips 2,3 --steps 2000 --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"]); print(json.dumps(d[\"job\"])); print(d[\"error\"][\"cause\"] if isinstance(d.get(\"error\"), dict) else d.get(\"error\"))"'
