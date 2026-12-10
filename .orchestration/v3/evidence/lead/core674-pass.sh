source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
R=~/tacit-wt/v3-core/.venv/bin/tt-robotics
cd ~/tacit-wt/v3-core
echo "== $(date -u +%H:%M:%SZ) status --stack stacks/reference.yaml --json (674.4)"; $R status --stack stacks/reference.yaml --json 2>/dev/null | python3 -c 'import json,sys; d=json.load(sys.stdin); print(sorted(d)); [print(" ", r.get("instance") or r.get("name"), r.get("chips"), r.get("port") or r.get("endpoint"), r.get("health"), r.get("bundle")) for r in (d.get("instances") or d.get("models") or [])]'
echo "== serve --stack stacks/policy-perception.yaml (expect: both running, reused, nothing started)"; /usr/bin/time -f "%es" $R serve --stack stacks/policy-perception.yaml 2>&1 | tail -12; echo "rc=${PIPESTATUS[0]}"
echo "== demo status"; $R demo status 2>&1 | tail -12
echo "== docker after"; docker ps --format '{{.Names}}\t{{.Status}}' | grep tt-model
echo "== done $(date -u +%H:%M:%SZ)"
