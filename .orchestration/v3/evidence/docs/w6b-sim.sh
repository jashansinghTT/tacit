#!/usr/bin/env bash
# docs train.md + sim.md, continued (CPU only; no chip run: train's window). After w6-train-sim.sh's cartpole run.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
RUN=tr_20261210-215049-cartpole
step "tt robotics train cartpole --backend cpu --chips 3"
step "ls ~/.local/share/tt-robotics-v3/docs-home/data/train/$RUN"
step "time tt robotics sim --checkpoint $RUN"
step "tt robotics sim --checkpoint $RUN --episodes 8 --no-video --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print({k: d[k] for k in (\"kind\",\"task\",\"where\",\"episodes\",\"state\",\"check\",\"video\")}); print(d[\"metrics\"])'"
step "tt robotics sim --env tcp://127.0.0.1:5599 --steps 5"
step "tt robotics train tracking12 --backend cpu --iterations 5 --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print({k: d[k] for k in (\"id\",\"task\",\"backend\",\"where\",\"state\",\"iteration\",\"iterations\",\"reward\",\"elapsed_s\",\"checkpoint\",\"machine\")}); print(json.dumps(d[\"job\"]))'"
echo "# end $(date -u), load: $(cut -d' ' -f1-3 /proc/loadavg)"
