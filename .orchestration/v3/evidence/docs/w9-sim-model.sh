#!/usr/bin/env bash
# docs sim.md: a served policy in the MuJoCo closed loop, on the CPU. The reference policy server (CPU, on the contract)
# with a Robot Lab policy (a copy of ~/.tacit/.../tr_9c700cd0/best.pt in /tmp/docs-sim) on 127.0.0.1:21060, then
# spec, check, sim (smoke test, then --task-check), and X-VLA's refusal (read-only: /health, /info).
# `bash -l w9-sim-model.sh > w9-sim-model.txt 2>&1`.
set -u
cd /tmp/docs-sim
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
PY=~/.local/share/tenstorrent/tools/tt-robotics/bin/python            # the Python tt installed TT-Robotics into
if ! tt robotics sim --help 2>/dev/null | grep -q -- --task-check; then  # the team's tt predates sim MODEL
  source ~/tacit/.orchestration/v3/evidence/docs/tt-main.sh; PY=~/tacit-wt/v3-docs/.venv/bin/python
  echo "# using main's build from ~/tacit-wt/v3-docs with the forwarder's environment"
fi
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# sim MODEL, $(date -u), $(tt robotics --version), load $(cut -d' ' -f1-3 /proc/loadavg)"
$PY -m tt_robotics_sim.serve --policy best.pt --port 21060 > /tmp/docs-sim/server.log 2>&1 &
SERVER=$!
for i in $(seq 60); do curl -s -m 1 http://127.0.0.1:21060/health > /dev/null && break; sleep 0.5; done
step 'curl -s http://127.0.0.1:21060/health; echo'
step 'tt robotics spec http://127.0.0.1:21060'
step 'tt robotics check http://127.0.0.1:21060'
step 'time tt robotics sim http://127.0.0.1:21060'
step 'tt robotics sim http://127.0.0.1:21060 --task-check --episodes 2 --no-video'
step 'tt robotics sim http://127.0.0.1:21060 --seconds 5 --sync --no-video --json | python3 -c "import json,sys; d=json.load(sys.stdin); print({k: d[k] for k in (\"kind\",\"model\",\"device\",\"contract\",\"smoke_test\",\"episodes\",\"state\",\"check\",\"notes\")})"'
[ "${DOCS_SKIP_XVLA:-}" ] || step 'tt robotics sim xvla-base-p150'   # read-only /health, /info of X-VLA (chip 3)
kill $SERVER; wait $SERVER 2>/dev/null
echo "# server stopped; its log:"; tail -5 /tmp/docs-sim/server.log
echo "# end $(date -u)"
