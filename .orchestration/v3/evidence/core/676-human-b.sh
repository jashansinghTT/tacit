#!/usr/bin/env bash
# DEVSTACK-676 human pass, part B (real chips: core's chip 1 only): `bash -l 676-human-b.sh > 676-human-b.txt 2>&1`.
# Re-serves the reference stack's speech co-host (unverified bundle) on chip 1 twice, through the web API's job and
# through the CLI answering tt's prompt; the stack ends as it began. Stops only through tt (v3 D2).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$(cat /tmp/core-676-home)"
URL="$(cat /tmp/core-676-url)"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
SPEECH=jashansinghTT/cohost-speech-blackhole
ps_() { tt model ps --json --no-probe | python3 -c "import json,sys; [print(s['name'], s['container'], s['status'], 'up', s['uptime_s'], 's') for s in json.load(sys.stdin)['served']]"; }
members() { for p in 21010/health 21011/v1/models 21012/v1/models 21013/; do printf "%s -> " "$p"; curl -sS -m 5 -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:$p" || true; done; }

echo "# 676 human pass B, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD), app $URL"
step 'ps_; docker inspect tt-model-cohost-speech-blackhole-p150 --format "started {{.State.StartedAt}} devices {{range .HostConfig.Devices}}{{.PathOnHost}} {{end}}"'
step 'time tt model stop $SPEECH'
step 'ps_'
# through the web API: a serve job (what the Models page does), followed with `logs JOB --follow`
step 'curl -sS -X POST -H "content-type: application/json" -d "{\"model\": \"$SPEECH\", \"yes\": true, \"device_id\": 1, \"port\": 21010, \"profile\": \"p150\"}" $URL/api/robotics/serve | tee /tmp/core-676-job.json; echo'
JOB=$(python3 -c "import json; print(json.load(open('/tmp/core-676-job.json'))['job']['id'])")
step "time TT_ROBOTICS_URL=$URL tt-robotics logs $JOB --follow | tail -25"
step "curl -sS $URL/api/jobs/$JOB | python3 -c \"import json,sys; j=json.load(sys.stdin); print(j['status'], j['cli']); r=j['result']; print({k: r.get(k) for k in ('ok','name','model','chips','endpoint','container','ready')}); print('members', (r.get('tt') or {}).get('members'))\""
step 'members; ps_'
# through the CLI, in a terminal: tt asks, the answer is yes, tt draws the ready card, then the next steps
step 'time tt model stop $SPEECH'
step 'time (printf "y\n" | script -qec "tt-robotics serve $SPEECH --device-id 1 --port 21010 --profile p150" /dev/null | tail -40)'
step 'members; ps_'
step 'TT_ROBOTICS_HOME=~/.tacit tt-robotics demo status'
step 'tt-robotics demo down'
echo; echo "# done $(date -u)"
