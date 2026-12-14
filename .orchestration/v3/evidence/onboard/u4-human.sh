#!/usr/bin/env bash
# ACCEPTANCE U4 human pass (v3 D40): `tt robotics` with no arguments, from a plain login shell.
#   bash -l u4-human.sh > u4-human.txt 2>&1
# The team's tt runs the v3/onboard branch through tt's own tool override (TT_TOOL_BIN_TT_ROBOTICS, tt's variable,
# not one of TT-Robotics'): the command a person types, `tt robotics`, with the forwarder's environment. Read only:
# nothing is started, stopped or served. A checkout's home is the checkout, so the app line reads that home's app.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-onboard/.venv/bin/tt-robotics" COLUMNS=150
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# U4 human pass, $(date -u), v3/onboard $(git -C ~/tacit-wt/v3-onboard rev-parse --short HEAD)"
echo "# TT_ROBOTICS_* variables set: $(env | grep -c '^TT_ROBOTICS_')"
echo "# SSH_CONNECTION=${SSH_CONNECTION:-<unset>}  USER=$USER"

# 1. Over SSH (this shell came in over SSH): what runs, the app, the ssh -L line, three commands
step 'time tt robotics'
# 2. The same box without SSH_CONNECTION: no ssh line
step 'env -u SSH_CONNECTION tt robotics'
# 3. Fast and opens no chip: every file the whole process tree opens, chip nodes counted
step 'strace -f -qq -e trace=open,openat -o /tmp/onboard-u4.strace tt robotics >/dev/null; echo "opened /dev/tenstorrent nodes: $(grep -c "/dev/tenstorrent" /tmp/onboard-u4.strace)"; echo "children: $(grep -oE "execve|clone" /tmp/onboard-u4.strace | wc -l)"'
step 'for i in 1 2 3; do /usr/bin/time -f "%e s" tt robotics >/dev/null; done'
# 4. --json: one document on stdout
step 'tt robotics --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print(\"running:\", [(g[\"name\"], g[\"chips\"]) for g in d[\"running\"]]); print(\"app:\", d[\"app\"]); print(\"ssh:\", d[\"ssh\"]); print(\"newcomer:\", d[\"newcomer\"]); [print(\"try:\", t[\"command\"], \"-\", t[\"why\"]) for t in d[\"try\"]]"'
step 'tt robotics --json status'
# 5. --help unchanged: the branch against main's install of the same version (the team's installed release)
step 'diff <(TT_TOOL_BIN_TT_ROBOTICS= tt robotics --help) <(tt robotics --help) && echo "--help: identical to the release"'
# 6. Run without tt: commands as typed
step '~/tacit-wt/v3-onboard/.venv/bin/tt-robotics | tail -6'
# 7. The app's address lines: `demo open` asks the app that answers on the default port
step 'tt robotics demo open'
step 'env -u SSH_CONNECTION tt robotics demo open'
echo
echo "# done $(date -u)"
