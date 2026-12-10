source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
R=~/tacit-wt/v3-core/.venv/bin/tt-robotics
echo "== $(date -u +%H:%M:%SZ) --version"; /usr/bin/time -f "%es" $R --version
echo "== --help"; $R --help
echo "== list"; /usr/bin/time -f "%es" $R list
echo "== list --json (summary)"; $R list --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print("catalog:", {k:d["catalog"].get(k) for k in ("device","command","stale","filter","age_s")}); [print(" ", r["role"], r["id"], "verified" if r["verified"] else "UNVERIFIED", "cached" if r["cached"] else "-", r["command"]) for r in d["models"]]'
echo "== list --cached | tail"; $R list --cached 2>&1 | tail -4
echo "== demo --help"; $R demo --help | head -30
echo "== old alias: recipes (stderr shown)"; $R recipes >/dev/null; echo "rc=$?"
echo "== old alias with --json (expect no stderr line)"; $R recipes --json 2>&1 >/dev/null | head -2; echo "rc=$?"
echo "== logs gr00t"; $R logs gr00t; echo "rc=$?"
echo "== unknown verb"; $R nope; echo "rc=$?"
