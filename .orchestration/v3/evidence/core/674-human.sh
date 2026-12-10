#!/usr/bin/env bash
# DEVSTACK-674 here / 676.2 / 677.3 human pass on the live box, nothing started or stopped:
# `bash -l 674-human.sh > 674-human.txt 2>&1`. tt-robotics is the v3/core branch's (worktree venv).
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export PATH="$HOME/tacit-wt/v3-core/.venv/bin:$PATH" COLUMNS=150
export TT_ROBOTICS_HOME="$(mktemp -d /tmp/core-674-home.XXXX)"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# 674 human pass, $(date -u), branch $(git -C ~/tacit-wt/v3-core rev-parse --short HEAD)"
# 674.1: the tt-model in use has deploy
step '~/.local/share/tenstorrent/bin/tt-model deploy --help | sed -n "2,4p;10,14p"'
step 'cat ~/tacit-wt/v3-core/stacks/reference.yaml | grep -v "^#"; cat ~/tacit-wt/v3-core/stacks/policy-perception.yaml | grep -v "^#"'
step 'docker ps --format "{{.Names}}" | grep tt-model'
# 674.4: a deployment's instances as JSON (chips, port, endpoint, health)
step 'tt-robotics status --stack reference --json | python3 -c "import json,sys; d=json.load(sys.stdin); [print(i[\"name\"], i[\"state\"], i[\"chips\"], i[\"port\"], i[\"container\"]) for i in d[\"instances\"]]; [print(\"  \", m[\"name\"], m[\"endpoint\"], m[\"health\"]) for m in d[\"models\"]]"'
step 'tt-robotics status --stack policy-perception'
# 676.2 / 674.2: serving the shipped reference stack when it runs: everything reused, every endpoint answers, exit 0
step 'tt-robotics serve --stack reference'
# a held chip is refused by name before anything starts (chip 3 runs another model than the stack's)
step 'tt-robotics serve --stack policy-perception --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"ok\"], d[\"instance\"], \"|\", d[\"error\"][\"cause\"], \"|\", d[\"error\"][\"consequence\"])"; echo "exit of serve: ${PIPESTATUS[0]}"'
step 'docker ps --format "{{.Names}}" | grep tt-model'
echo; echo "# done $(date -u)"
