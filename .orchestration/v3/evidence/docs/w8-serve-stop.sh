#!/usr/bin/env bash
# docs first-steps.md step 2 and run.md "Stopping a model": the lead's chip-3 slot (22:16-22:32Z). From a fresh
# bash -l through the team's tt: stop X-VLA, serve it again on the same chip and port, then status, spec, check,
# logs. `bash -l w8-serve-stop.sh > w8-serve-stop.txt 2>&1`.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# chip-3 cycle, $(date -u), $(tt robotics --version)"
step 'tt robotics status'
step 'time tt robotics stop xvla-base-p150'
step 'tt robotics status; cat /proc/driver/tenstorrent/3/pids 2>/dev/null; docker ps --format "{{.Names}}" | grep xvla || echo "no xvla container"'
step 'time tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000'
step 'tt robotics status'
step 'tt robotics check'
step 'tt robotics logs xvla-base-p150 | grep -v "GET /health" | grep -i "ready\|warm\|Loading weights\|Uvicorn running" | head -8'
echo "# end $(date -u)"
