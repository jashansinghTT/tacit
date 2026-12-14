source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
cd /tmp/lead-ui/pol
R=~/tacit-wt/v3-policy/.venv/bin/tt-robotics
F=~/tacit-wt/v3-policy/tests/fixtures/policy
echo "== $(date -u +%H:%M:%SZ) check --recorded GR00T-N1.7 (device-free)"; $R check --recorded $F/GR00T-N1.7-3B-p150 2>&1 | tail -8; echo "rc=$?"
echo "== spec (no MODEL: the one running policy)"; $R spec 2>&1 | head -30
echo "== check (demo request)"; $R check 2>&1 | tail -12
echo "== check --print"; $R check --print > print.txt 2>&1; cat print.txt | tail -6
CURL=$(grep -m1 '^curl ' print.txt); echo "-- pasting: ${CURL:0:140}..."; eval "$CURL" > curl-out.json; echo "curl rc=$?"; python3 -c 'import json; d=json.load(open("curl-out.json")); print("curl answer keys:", sorted(d)[:6], "groups:", {k: (len(v), len(v[0])) for k,v in d.get("actions",{}).items()} if isinstance(d.get("actions"),dict) else type(d.get("actions")))'
P=$(grep -o -- '--data-binary @[^ ]*' print.txt | head -1 | sed 's/--data-binary @//'); echo "payload file: $P"
python3 - "$P" <<'PY'
import json,sys
b=json.load(open(sys.argv[1])); imgs=b.get("images") or b.get("image")
if isinstance(imgs,dict) and len(imgs)>1:
    k=sorted(imgs)[0]; del imgs[k]; print("removed camera", k)
elif isinstance(imgs,dict):
    k=list(imgs)[0]; del imgs[k]; print("removed only camera", k)
json.dump(b,open("bad.json","w"))
PY
echo "== check --observation bad.json (expect the field named, exit 1)"; $R check --observation bad.json 2>&1 | tail -10; echo "rc=$?"
echo "== bench -n 30"; $R bench -n 30 2>&1 | tail -14
echo "== done $(date -u +%H:%M:%SZ)"
