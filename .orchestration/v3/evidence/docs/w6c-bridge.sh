#!/usr/bin/env bash
# docs sim.md: the env bridge on loopback (no GPU here): tt_rsl_rl's own server in its loopback mode on 127.0.0.1:21059
# (CPU), then `sim --env` and a short CPU `train --env` against it. `bash -l w6c-bridge.sh > w6c-bridge.txt 2>&1`.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
T=$TT_ROBOTICS_HOME/tools/tt_rsl_rl
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
$T/venv/bin/python $T/src/scripts/isaac_env_server.py --local-env tracking12 --endpoint tcp://127.0.0.1:21059 > /tmp/docs-env-server.log 2>&1 &
SERVER=$!
sleep 8
step 'tt robotics sim --env tcp://127.0.0.1:21059 --steps 50'
step 'tt robotics train --env tcp://127.0.0.1:21059 --backend cpu --iterations 10'
sleep 2; kill $SERVER 2>/dev/null; wait $SERVER 2>/dev/null
echo "# server log:"; cat /tmp/docs-env-server.log
