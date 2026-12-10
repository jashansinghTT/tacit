source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
G=/tmp/lead-gate-train
export PYTHONPATH=$G/backend:$G/sim TT_ROBOTICS_HOME=/tmp/lead-ui/trainhome
R="$HOME/tacit-wt/v3-train/.venv/bin/python -m tt_robotics.cli"
echo "== $(date -u +%H:%M:%SZ) --help (Train/Simulate panels)"; $R --help 2>&1 | sed -n '/Run/,/Reference/p' | head -24
echo "== train --list"; $R train --list 2>&1 | head -16
echo "== $(date -u +%H:%M:%SZ) train cartpole --backend cpu --iterations 20"; /usr/bin/time -f "%es" $R train cartpole --backend cpu --iterations 20 2>&1 | tail -10; 
echo "== $(date -u +%H:%M:%SZ) real Ctrl-C: pendulum, SIGINT after 12 s"; timeout -s INT 12 $R train pendulum --backend cpu --iterations 300 > ctrlc.txt 2>&1; echo "rc=$?"; tail -8 ctrlc.txt
echo "== sim --checkpoint (newest cartpole run)"; RUN=$(ls -td /tmp/lead-ui/trainhome/data/train/tr_*cartpole* 2>/dev/null | head -1); echo "run=$RUN"; /usr/bin/time -f "%es" $R sim --checkpoint "$RUN" --episodes 8 2>&1 | tail -10
echo "== chips (via the API module, read-only)"; $HOME/tacit-wt/v3-train/.venv/bin/python -c "from tt_robotics.robotics import chips; import json; b=chips.board(); print(json.dumps(b)[:600])"
echo "== done $(date -u +%H:%M:%SZ)"
