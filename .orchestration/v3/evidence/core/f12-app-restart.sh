#!/usr/bin/env bash
# qa F12 (lead 21:57Z): restart only the reference app, from the team's tt (it ships the web build), in the demo home,
# on the same port. The models keep serving. `bash -l f12-app-restart.sh > f12-app-restart.txt 2>&1`
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/demo-home" COLUMNS=150
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }
echo "# F12 app restart, $(date -u); tt = $(command -v tt) ($(tt robotics --version 2>&1 | head -1))"
step 'curl -s -m 5 http://127.0.0.1:8711/api/health; echo; docker ps --format "{{.Names}} {{.Status}}" | grep -E "tt-model-(cohost|gpt|xvla)" | sort'
step 'tt robotics demo down --keep-models'
step 'tt robotics ui --port 8711'
step 'curl -s -m 5 http://127.0.0.1:8711/api/health; echo; curl -s -m 5 http://127.0.0.1:8711/ | grep -o "<title>[^<]*</title>"; tr "\0" " " < /proc/$(curl -s -m 5 http://127.0.0.1:8711/api/health | python3 -c "import json,sys; print(json.load(sys.stdin)[\"pid\"])")/cmdline; echo'
step 'tt robotics demo status | head -8; docker ps --format "{{.Names}} {{.Status}}" | grep -E "tt-model-(cohost|gpt|xvla)" | sort'
echo; echo "# done $(date -u)"
