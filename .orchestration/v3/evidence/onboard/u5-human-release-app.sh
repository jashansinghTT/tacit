#!/usr/bin/env bash
# ACCEPTANCE U5 human pass (v3 D41), first run: `demo ingest VIDEO`, `demo run SKILL`, the Next lines, a long form.
#   bash -l u5-human-release-app.sh > u5-human-release-app.txt 2>&1
# The team's tt runs the v3/onboard branch (tt's tool override). Stand-in until core's one-home slice (D38) is on
# main: TT_ROBOTICS_HOME points at the release's demo home, whose app (2.1.0b1) answers on :8711; core moves this
# home's skills to ~/.tt-robotics. Ordinary requests to the reference models on chips 0-2; nothing served or stopped.
set -u
cd ~
source ~/tacit/.orchestration/v3/env.sh
export TT_TOOL_BIN_TT_ROBOTICS="$HOME/tacit-wt/v3-onboard/.venv/bin/tt-robotics" COLUMNS=150
export TT_ROBOTICS_HOME="$HOME/.local/share/tt-robotics-v3/demo-home"
S="$TT_ROBOTICS_HOME/data/samples"
step() { echo; echo "\$ $*"; echo "# $(date -u +%H:%M:%SZ)"; eval "$@"; echo "[exit $?]"; }

echo "# U5 human pass (release app stand-in), $(date -u), v3/onboard $(git -C ~/tacit-wt/v3-onboard rev-parse --short HEAD)"
step 'tt robotics demo --help | sed -n "/Skills and lessons/,/╰/p"'
step 'tt robotics demo ingest --help | head -4'
# the short form on a sample video, the way the first screen and demo up name it
step 'time tt robotics demo ingest "$S/vase.mp4" --title "QA onboard: vase (demo ingest)" --expert "Onboard QA" --consent 2>&1 | tail -12'
SID=$(curl -s "http://127.0.0.1:8711/api/skills?include_test=1" | python3 -c "import json,sys; print(next(s['id'] for s in json.load(sys.stdin) if s['title'] == 'QA onboard: vase (demo ingest)'))")
echo "# skill: $SID"
# the Next line's command, exactly as printed
step "time tt robotics demo run $SID --preset quick 2>&1 | tail -30"
# a long form still works, and its Next line names the short form too
step 'time tt robotics demo skill ingest "$S/jars.mp4" --title "QA onboard: jars (skill ingest)" 2>&1 | tail -6'
step 'tt robotics demo task init --help | head -4'
echo
echo "# done $(date -u)"
