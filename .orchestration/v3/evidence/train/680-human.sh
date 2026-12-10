#!/bin/bash
# train slice 1, human pass (v3 D14): run as `bash -l 680-human.sh` (a fresh login shell). The commands a developer types in a
# checkout of TT-Robotics (CONTRIBUTING: .venv/bin/tt-robotics); `tt robotics …` runs the same CLI once this is on main.
# Chip runs and the real Ctrl-C on a chip were done in the lead's chip-3 window (680.2-680.4-chip-run-and-ctrl-c.md).
cd ~/tacit-wt/v3-train || exit 1
TR=.venv/bin/tt-robotics
step() { echo; echo "### $(date -u +%T)  \$ ${*/#.venv\/bin\/tt-robotics/tt-robotics}"; "$@"; echo "[exit $?]"; }
echo "# fresh login shell: $(date -u)  shell=$0 login=$(shopt -q login_shell && echo yes || echo no)  load $(cut -d' ' -f1-3 /proc/loadavg)"
step $TR --version
step $TR --help
step $TR train --help
step $TR train --list
step $TR train cartpole --backend cpu
RUN=$(ls -td data/train/tr_*-cartpole | head -1 | xargs basename)
step $TR sim --help
step $TR sim --checkpoint "$RUN"
# Only free chips (680.3). These two would train on a free chip, and no chip is lent to train now: they run only if every
# chip they could take is held (by the demo stack on 0-2 and policy on 3), else they are skipped and say so.
held() { .venv/bin/python -c "
import sys
from tt_robotics.robotics import chips
h = chips.holders()
sys.exit(0 if all(h.get(int(c)) is not None for c in sys.argv[1:]) else 1)" "$@"; }
if held 0 1 2 3; then step $TR train cartpole; else echo "### $(date -u +%T)  skipped \`tt-robotics train cartpole\`: a chip is free"; fi
if held 0; then step $TR train cartpole --chips 0; else echo "### $(date -u +%T)  skipped \`--chips 0\`: chip 0 is free"; fi
step $TR train cartpole --backend cpu --chips 3
step $TR train --job /dev/null
echo; echo "# done $(date -u)"
