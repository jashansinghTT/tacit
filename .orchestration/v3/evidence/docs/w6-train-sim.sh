#!/usr/bin/env bash
# docs train.md + sim.md, CPU only (lead 21:50Z: CPU and recorded specs during train's window): a fresh home, so the
# first `train` installs tt_rsl_rl as a new user's would. `bash -l w6-train-sim.sh > w6-train-sim.txt 2>&1`.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# train/sim, $(date -u), load: $(cut -d' ' -f1-3 /proc/loadavg)"
step 'tt robotics train --list'
step 'time tt robotics train cartpole --backend cpu'
# (No `train cartpole` without --backend cpu here: with a chip free it would start a chip run. Playback and the
#  rest are in w6b-sim.sh, the bridge in w6c-bridge.sh.)
echo "# end $(date -u), load: $(cut -d' ' -f1-3 /proc/loadavg)"
