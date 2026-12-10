#!/usr/bin/env bash
# Message a v3 card: append to its inbox.md and, if its session is not running, resume it so it
# reads the message. Returns at once (never waits on the session).
#   msg.sh <card> "<message>"        FROM=<sender> overrides the sender (default: lead)
set -uo pipefail
card="${1:?usage: msg.sh <card> <message>}"; shift
text="$*"
ROOT="$HOME/tacit"
inbox="$ROOT/.orchestration/v3/cards/$card/inbox.md"
mkdir -p "$(dirname "$inbox")"
printf '\n## %s from %s\n\n%s\n' "$(date -Is)" "${FROM:-lead}" "$text" >> "$inbox"
pidf="$ROOT/.orchestration/v3/cards/$card/pid"
if [ -s "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; then
  echo "queued for $card (its session is running and reads inbox.md between steps)"
elif [ "$card" != lead ] && ! python3 - "$ROOT/.orchestration/v3/board.json" "$card" <<'PY'
import json, sys
board = json.load(open(sys.argv[1]))
sys.exit(0 if any(c.get("id") == sys.argv[2] and c.get("enabled", True) for c in board.get("cards", [])) else 1)
PY
then
  echo "queued for $card (card not enabled; it reads inbox.md when it starts)"
else
  "$ROOT/deploy/team/v3/launch.sh" "$card" "You have a new message from ${FROM:-lead} at the end of your card's inbox.md. Read it, act on it, and update status.md."
fi
