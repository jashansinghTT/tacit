#!/usr/bin/env bash
# docs stacks.md: serve --stack --dry-run only plans (core slice 6, team tt 2edb86c; lead 21:56Z checked it starts
# nothing). docker ps before and after to show it. `bash -l w3b-stack-dry-run.sh > w3b-stack-dry-run.txt 2>&1`.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step 'tt robotics --version'
step 'docker ps --format "{{.Names}}\t{{.Status}}" | sort > /tmp/docs-ps-before.txt; cat /tmp/docs-ps-before.txt'
step 'tt robotics serve --stack policy-perception --dry-run'
step 'tt robotics serve --stack reference --port 1234'
step 'docker ps --format "{{.Names}}\t{{.Status}}" | sort > /tmp/docs-ps-after.txt; diff <(cut -f1 /tmp/docs-ps-before.txt) <(cut -f1 /tmp/docs-ps-after.txt) && echo "same containers before and after"'
