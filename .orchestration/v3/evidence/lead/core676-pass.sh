source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
R=~/tacit-wt/v3-core/.venv/bin/tt-robotics
echo "== $(date -u +%H:%M:%SZ) serve --help"; $R serve --help | head -30
echo "== serve GR00T N1.6 --dry-run"; $R serve changh95/GR00T-N1.6-3B-p150 --device-id 3 --dry-run 2>&1 | tail -15; echo "rc=$?"
echo "== tt serve same --dry-run (compare)"; tt serve changh95/GR00T-N1.6-3B-p150 --device-id 3 --dry-run 2>&1 | tail -6
echo "== unverified with --json (no TTY): expect refusal card, exit 2"; $R serve jashansinghTT/cohost-speech-blackhole --json </dev/null; echo "rc=$?"
echo "== serve with no model"; $R serve </dev/null; echo "rc=$?"
