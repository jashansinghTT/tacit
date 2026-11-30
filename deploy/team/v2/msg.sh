#!/usr/bin/env bash
# Message a v2 card: append to its inbox.md and, if its session is not running, resume it so it
# reads the message. Returns at once (never waits on the session).
#   msg.sh <card> "<message>"        FROM=<sender> overrides the sender (default: lead)
set -uo pipefail
card="${1:?usage: msg.sh <card> <message>}"; shift
text="$*"
ROOT="$HOME/tacit"
inbox="$ROOT/.orchestration/v2/cards/$card/inbox.md"
mkdir -p "$(dirname "$inbox")"
printf '\n## %s from %s\n\n%s\n' "$(date -Is)" "${FROM:-lead}" "$text" >> "$inbox"
pidf="$ROOT/.orchestration/v2/cards/$card/pid"
if [ -s "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; then
  echo "queued for $card (its session is running and reads inbox.md between steps)"
else
  "$ROOT/deploy/team/v2/launch.sh" "$card" "You have a new message from ${FROM:-lead} at the end of your card's inbox.md. Read it, act on it, and update status.md."
fi
