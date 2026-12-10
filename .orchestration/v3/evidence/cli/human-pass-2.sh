#!/usr/bin/env bash
# cli human pass, part 2: forwarded verbs that exist in TT-Robotics main 22bdfb6 (core slices 1-2). Same rules as
# human-pass.sh: a fresh login shell with a clean environment per command, env.sh, only documented commands.
set -u
run() {
  echo
  echo "\$ $*        # $(date -u '+%H:%M:%S')Z"
  env -i HOME="$HOME" USER="$USER" LOGNAME="$USER" TERM=xterm-256color COLUMNS=100 \
    bash -l -c "source ~/tacit/.orchestration/v3/env.sh; cd ~; $*" 2>&1
  echo "[exit $?]"
}
echo "# cli human pass part 2, $(date -u)"
run 'tt robotics'
run 'tt robotics -h | head -4'
run 'tt robotics list'
run "tt robotics list --json | jq '.models | length'"
run "tt robotics list --json | jq -r '.models[] | select(.verified) | .id'"
run 'tt robotics serve --help | head -3'
echo
echo "# end $(date -u)"
