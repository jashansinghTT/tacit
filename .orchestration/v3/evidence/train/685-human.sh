#!/bin/bash
# train slice 2, human pass for 685.1 / 685.3 (v3 D14): run as `bash -l 685-human.sh`. The reference server (policy's, on
# the contract) serves a real Robot Lab policy on train's port 21053 (started before: python -m tt_robotics_sim.serve).
cd ~/tacit-wt/v3-train || exit 1
TR=.venv/bin/tt-robotics
step() { echo; echo "### $(date -u +%T)  \$ ${*/#.venv\/bin\/tt-robotics/tt-robotics}"; "$@"; echo "[exit $?]"; }
echo "# fresh login shell: $(date -u)  login=$(shopt -q login_shell && echo yes || echo no)  load $(cut -d' ' -f1-3 /proc/loadavg)"
step $TR sim --help
step $TR sim http://127.0.0.1:21053
step $TR sim http://127.0.0.1:21053 --task-check --episodes 2 --no-video
step $TR sim http://127.0.0.1:21053 --seconds 5 --sync --no-video
# X-VLA serves on chip 3 (policy's model; only /health and /info are read): the scene cannot feed it.
step $TR sim xvla-base-p150
echo; echo "# done $(date -u)"
