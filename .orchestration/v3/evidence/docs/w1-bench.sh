#!/usr/bin/env bash
# docs first-steps.md step 5 + bench.md: quiet benches of X-VLA (chip 3, :20000), read-only, after train's window (lead
# 21:55Z). No --load (it loads the shared vision co-host and the host; policy's recorded --load run is quoted instead).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ) load $(cut -d' ' -f1-3 /proc/loadavg)"; eval "$@"; echo "[exit $?]"; }
step 'tt robotics bench'
step 'tt robotics bench xvla-base-p150 -n 100 --control-hz 10'
step 'tt robotics bench xvla-base-p150 -n 20 --rate 2 --execute 10 --control-hz 10'
step 'tt robotics bench xvla-base-p150 -n 20 --json > /tmp/docs-bench.json; python3 -c "import json; d=json.load(open(\"/tmp/docs-bench.json\")); print(json.dumps({k: d[k] for k in (\"n\",\"rate_hz\",\"achieved_hz\",\"errors\",\"latency_ms\",\"horizon\",\"control\",\"load\",\"loaded\")}, indent=1))"'
echo "# end $(date -u) load $(cut -d' ' -f1-3 /proc/loadavg)"
