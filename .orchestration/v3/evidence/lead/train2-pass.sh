# Lead's pass of train slice 2 (main + 63fe85b merged, scratch checkout /tmp/lead-train2), from bash -l.
source ~/tacit/.orchestration/v3/env.sh
export PYTHONPATH=/tmp/lead-train2/backend:/tmp/lead-train2/sim COLUMNS=140
PY=~/tacit/.venv/bin/python
TR="$PY -m tt_robotics.cli"
cd /tmp/lead-train2-run
$PY -m tt_robotics_sim.serve --policy /tmp/lead-train2-run/best.pt --port 21093 > serve.log 2>&1 &
SP=$!; timeout 60 bash -c 'until curl -s -o /dev/null http://127.0.0.1:21093/health; do sleep 1; done'
step() { echo; echo "### $(date -u +%T)  \$ tt-robotics ${*}"; $TR "$@"; echo "[exit $?]"; }
echo "# $(date -u)  login=$(shopt -q login_shell && echo yes || echo no)"
step sim http://127.0.0.1:21093 --task-check --episodes 2 --no-video
step sim http://127.0.0.1:21093 --seconds 5 --no-video
step sim xvla-base-p150
step train --restore
kill $SP; echo; echo "# done $(date -u)"
