#!/usr/bin/env bash
# Live pass after train's window (lead 21:25Z items): the demo stack as it is, `serve --stack --dry-run` starting
# nothing, and the refusals. Starts and stops no model. `bash -l refusals-live.sh > refusals-live.txt 2>&1`.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/demo-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
ps_() { docker ps --format '{{.Names}} {{.Status}}' | grep -E 'tt-model-(cohost|gpt|xvla)' | sort; }

echo "# live pass, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD), home $TT_ROBOTICS_HOME"
step 'ps_; tt-robotics status'
step 'tt-robotics demo status | head -9'
# a dry run plans only: all running here, so nothing to start, and docker is the same after
step 'ps_ > /tmp/core-ps-before; tt-robotics serve --stack reference --dry-run; tt-robotics serve --stack policy-perception --dry-run --json | python3 -c "import json,sys; d=json.load(sys.stdin); print({k: d[k] for k in (\"dry_run\", \"to_start\", \"reused\")}, [(i[\"name\"], i[\"state\"], i[\"port\"], i[\"why\"]) for i in d[\"instances\"]])"; ps_ > /tmp/core-ps-after; diff /tmp/core-ps-before /tmp/core-ps-after && echo "docker unchanged"'
# a one-model flag with --stack is refused, nothing runs
step 'tt-robotics serve --stack reference --port 9000; echo "exit $?"'
# a held chip in a dry run: the fault file's llm (gpt-oss with an extra flag) is the same model, so reused; a
# different model on chip 2 is refused by name
step 'printf "deployment: probe\ninstances:\n  - {name: other, model: changh95/xvla-base-p150, chips: [2], port: 21099}\n" > /tmp/core-probe.yaml; tt-robotics serve --stack /tmp/core-probe.yaml --dry-run --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"], \"|\", d[\"error\"][\"cause\"], \"|\", d[\"error\"][\"consequence\"])"'
# one bring-up at a time: hold the lock in another process, then try
step '(python3 -c "from tt_robotics.robotics import stacks; import time
with stacks.bring_up_lock(\"live pass: a held lock\"): time.sleep(8)" &) ; sleep 2; tt-robotics serve --stack reference --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"], \"|\", d[\"error\"][\"cause\"])"; sleep 7'
# the telemetry reader is a watcher; holders now
step 'python3 -c "from tt_robotics.robotics import chips, stacks
w = {}; h = chips.holders(watchers=w)
print(\"watchers\", {c: sorted(set(v)) for c, v in w.items()})
print(\"held for a bring-up\", {c: (x.kind, x.name) for c, x in stacks._chip_holders().items()})"'
# the vision row stops by a manifest from another home when this home has none (a scratch home)
step 'TT_ROBOTICS_HOME=$(mktemp -d /tmp/core-scratch.XXXX) python3 -c "from tt_robotics.robotics import running
print({r.name: r.target for r in running.running(probe=False) if r.group == \"vision\" or r.name == \"vision\"})"'
step 'ps_'
echo; echo "# done $(date -u)"
