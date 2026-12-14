#!/usr/bin/env bash
# The cli card's human pass (v3 D14): each command typed into a fresh login shell with a clean environment,
# exactly as a person on this box would (env.sh is the team's documented setup; it puts the integration tt first
# on PATH). Prints a transcript: the command, its output, its exit code, the time.
set -u
run() {
  echo
  echo "\$ $*        # $(date -u '+%H:%M:%S')Z"
  env -i HOME="$HOME" USER="$USER" LOGNAME="$USER" TERM=xterm-256color COLUMNS=100 \
    bash -l -c "source ~/tacit/.orchestration/v3/env.sh; cd ~; $*" 2>&1
  echo "[exit $?]"
}
echo "# cli human pass, $(date -u)"
run 'command -v tt; tt --version'
run 'tt --help'
run 'tt self tools | grep -E "Name|tt-robotics|tt-model"'
run 'time tt robotics --help'
run 'tt robotics --version'
run 'tt robotics status --json'
run 'tt robotics no-such-verb'
run 'tt self tools | grep -E "tt-robotics|tt-model"'
run 'tt serve --help'
run "tt model list --community --json --hw p300x2 | jq -r '.models[] | select(.pipeline_tag==\"robotics\") | .name'"
echo
echo "# end $(date -u)"
