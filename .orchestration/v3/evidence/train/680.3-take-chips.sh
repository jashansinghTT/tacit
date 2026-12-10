#!/bin/bash
# train slice 2: the --take-chips window (v3 D29, D30), run as `bash -l 680.3-take-chips.sh STEP` (a fresh login shell).
# From the demo home (only it has the vision co-host's build, so only from there can vision be served again), with the
# runs written to the worktree's data. STEP: before | setup | two | four | kill | restore | after.
source ~/tacit/.orchestration/v3/env.sh   # the team's tt (and its pinned tt-model), Node 24, uv
cd ~/tacit-wt/v3-train || exit 1
export TT_ROBOTICS_HOME=$HOME/.local/share/tt-robotics-v3/demo-home
export TT_ROBOTICS_DATA=$HOME/tacit-wt/v3-train/data
TR=.venv/bin/tt-robotics
step() { echo; echo "### $(date -u +%T)  \$ ${*/#.venv\/bin\/tt-robotics/tt-robotics}"; "$@"; echo "[exit $?]"; }
models() {   # what tt serves: model, container, chips, port, profile (the restore must give back exactly this)
  echo; echo "### $(date -u +%T)  tt model ps (model · container · chips · port · profile)"
  tt model ps --json --no-probe > "${TMPDIR:-/tmp}/train-take-ps.json"
  python3 - "${TMPDIR:-/tmp}/train-take-ps.json" <<'PY'
import json, sys
for s in sorted(json.load(open(sys.argv[1]))["served"], key=lambda s: s.get("devices") or []):
    print("  %-42s %-46s chips %-6s port %-6s %s" % (s["name"], s["container"], s.get("devices"), s["port"], s.get("profile")))
PY
}
board() { .venv/bin/python - <<'PY'
from tt_robotics.robotics import chips
for c, h in chips.holders().items():
    print("  chip %d: %s" % (c, h.describe() if h else "free"))
PY
}
echo "# $1 · fresh login shell: $(date -u)  login=$(shopt -q login_shell && echo yes || echo no)  load $(cut -d' ' -f1-3 /proc/loadavg)"
echo "# TT_ROBOTICS_HOME=$TT_ROBOTICS_HOME  TT_ROBOTICS_DATA=$TT_ROBOTICS_DATA  $(git log --oneline -1)  tt=$(command -v tt)"
case "$1" in
  before|after)
    models; echo; echo "### $(date -u +%T)  chips"; board
    step $TR status
    step $TR status --stack reference ;;
  setup)
    step $TR train --setup cartpole ;;
  two)
    step $TR train cartpole --chips 0,1 --take-chips
    models; board ;;
  four)
    step $TR train cartpole --chips 0,1,2,3 --take-chips
    models; board ;;
  kill)        # a run killed mid-training (SIGKILL: nothing of it runs on): its record stays; `train --restore` finishes it
    # one chip (vision's): a mesh of several chips does not open on this box (tt-metal 0.81.1, see 680.3-take-chips.md)
    mark=$(mktemp); $TR train cartpole --chips 0 --take-chips --iterations 3000 &
    pid=$!
    for _ in $(seq 600); do      # until the new run has trained 10 iterations on the taken chips
      sleep 1; run=$(find "$TT_ROBOTICS_DATA"/train -maxdepth 2 -name run.json -newer "$mark" | head -1)
      [ -n "$run" ] && python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); sys.exit(0 if r["state"]=="running" and r["iteration"]>=10 else 1)' "$run" && break
    done
    echo; echo "### $(date -u +%T)  kill -9 $pid (the tt-robotics train process, mid-run)"; kill -9 $pid; wait $pid; echo "[exit $?]"
    sleep 3; models; board
    echo; echo "### $(date -u +%T)  the restore record"; ls -t "$TT_ROBOTICS_DATA"/train/take-chips/*.json | head -1 | xargs cat ;;
  restore)
    step $TR train --restore
    models; board ;;
  *) echo "usage: $0 before|setup|two|four|kill|restore|after"; exit 2 ;;
esac
echo; echo "# done $(date -u)"
