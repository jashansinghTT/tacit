source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
R=~/tacit-wt/v3-core/.venv/bin/tt-robotics
echo "== $(date -u +%H:%M:%SZ) status"; /usr/bin/time -f "%es" $R status 2>&1 | grep -v "old state directory"
echo "== status --json (summary)"; $R status --json 2>/dev/null | python3 -c 'import json,sys; d=json.load(sys.stdin); print("keys", sorted(d)); print("app", d.get("app")); print("free", d.get("free_chips")); [print(" ", r["name"], r["chips"], r["health"], r.get("why") or "", r["commands"]) for r in d["models"]]'
echo "== logs whisper --tail 3"; $R logs whisper --tail 3 2>&1 | grep -v "old state directory" | cut -c1-160; echo "rc=$?"
echo "== stop hamer (co-host member alone: expect refusal, exit 2, nothing stopped)"; $R stop hamer </dev/null 2>&1 | grep -v "old state directory"; echo "rc=$?"
echo "== stop nosuch"; $R stop nosuch </dev/null 2>&1 | grep -v "old state directory" | tail -4; echo "rc=$?"
echo "== who listens on 8710/8711"; ss -tlnp 2>/dev/null | grep -E ":871[01] " | sed 's/.*users:/users:/'
echo "== done $(date -u +%H:%M:%SZ)"
