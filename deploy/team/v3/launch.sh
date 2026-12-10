#!/usr/bin/env bash
# Start (or resume) a v3 card's session in its own window of tmux session tt-robotics-v3 and return at
# once. The session itself runs deploy/team/v3/run.sh; nothing waits on it.
#   launch.sh <card> [message]
set -uo pipefail
card="${1:?usage: launch.sh <card> [message]}"; shift || true
msg="${1:-}"
SESSION="${SESSION:-tt-robotics-v3}"
ROOT="$HOME/tacit"
mkdir -p "$ROOT/logs/team-v3"
pidf="$ROOT/.orchestration/v3/cards/$card/pid"
if [ -s "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; then
  echo "$card is already running (pid $(cat "$pidf"))"; exit 0
fi
tmux has-session -t "$SESSION" 2>/dev/null || tmux new-session -d -s "$SESSION" -n shell
tmux kill-window -t "$SESSION:$card" 2>/dev/null || true
tmux new-window -d -t "$SESSION" -n "$card" "bash $ROOT/deploy/team/v3/run.sh $card $(printf '%q' "$msg")"
echo "[$(date -Is)] launch $card" >> "$ROOT/logs/team-v3/events.log"
echo "launched $card in tmux $SESSION:$card"
