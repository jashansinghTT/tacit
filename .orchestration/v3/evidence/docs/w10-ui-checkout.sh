#!/usr/bin/env bash
# docs demo.md: `ui` from a checkout that has no web build (core 2e4c47f's notice), on the docs port 8770, then
# `demo down --keep-models` stops only that app. `bash -l w10-ui-checkout.sh > w10-ui-checkout.txt 2>&1`.
set -u
cd ~/tacit-wt/v3-docs
source ~/tacit/.orchestration/v3/env.sh
export COLUMNS=120 TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/docs-home"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
step '.venv/bin/tt-robotics --version; ls web/dist/index.html'
step '.venv/bin/tt-robotics ui --port 8770'
step 'curl -s http://127.0.0.1:8770/ | head -c 120; echo'
step '.venv/bin/tt-robotics demo down --keep-models'
