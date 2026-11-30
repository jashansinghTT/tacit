#!/usr/bin/env bash
# Start (or resume) a v2 card's session in its own window of tmux session tacit-v2 and return at
# once. The session itself runs deploy/team/v2/run.sh; nothing waits on it.
#   launch.sh <card> [message]
set -uo pipefail
card="${1:?usage: launch.sh <card> [message]}"; shift || true
msg="${1:-}"
SESSION="${SESSION:-tacit-v2}"
ROOT="$HOME/tacit"
pidf="$ROOT/.orchestration/v2/cards/$card/pid"
if [ -s "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; then
  echo "$card is already running (pid $(cat "$pidf"))"; exit 0
fi
tmux has-session -t "$SESSION" 2>/dev/null || tmux new-session -d -s "$SESSION" -n shell
tmux kill-window -t "$SESSION:$card" 2>/dev/null || true
tmux new-window -d -t "$SESSION" -n "$card" "bash $ROOT/deploy/team/v2/run.sh $card $(printf '%q' "$msg")"
echo "[$(date -Is)] launch $card" >> "$ROOT/logs/team-v2/events.log"
echo "launched $card in tmux $SESSION:$card"
