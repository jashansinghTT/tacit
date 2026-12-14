#!/usr/bin/env bash
# TT-Robotics v3 team supervisor. Runs in tmux window tt-robotics-v3:super and keeps the team going while
# nobody is watching. Every TICK seconds:
#   - honours .orchestration/STOP or .orchestration/v3/STOP (start nothing) and v3/DONE (exit);
#   - resumes every enabled worker card whose session is not running and whose status.md State
#     is not done/blocked/review/paused (at most MAX_RESUMES starts per card per UTC day, and not
#     within BACKOFF seconds of its last exit);
#   - runs the lead when it is not running and LEAD_EVERY seconds have passed since its last run,
#     or sooner (after 10 min) when a card is waiting in review.
set -uo pipefail
ROOT="$HOME/tacit"
V3="$ROOT/.orchestration/v3"
LOGD="$ROOT/logs/team-v3"
EV="$LOGD/events.log"
TICK="${TICK:-300}"
LEAD_EVERY="${LEAD_EVERY:-1800}"
MAX_RESUMES="${MAX_RESUMES:-12}"
MAX_LEAD="${MAX_LEAD:-48}"
BACKOFF="${BACKOFF:-600}"
TEAM="$ROOT/deploy/team/v3"
mkdir -p "$LOGD"

say() { echo "[$(date -Is)] supervisor: $*" >> "$EV"; }
alive() { local p; p="$(cat "$V3/cards/$1/pid" 2>/dev/null)"; [ -n "$p" ] && kill -0 "$p" 2>/dev/null; }
state() {
  sed -n 's/^State:[[:space:]]*//p' "$V3/cards/$1/status.md" 2>/dev/null | head -1 \
    | awk '{print tolower($1)}' | tr -d '*:,.`'
}
workers() {
  python3 - "$V3/board.json" <<'PY'
import json, sys
board = json.load(open(sys.argv[1]))
for card in board.get("cards", []):
    if card.get("id") != "lead" and card.get("enabled", True):
        print(card["id"])
PY
}
starts_today() { grep -c "^\[$(date +%F).*\(start\|resume\) $1 session" "$EV" 2>/dev/null || true; }
# A TT-Robotics card whose branch head is already in main has been merged: its review is over.
merged() {
  case "$1" in cli|lead) return 1 ;; esac
  git -C "$ROOT" merge-base --is-ancestor "v3/$1" main 2>/dev/null
}
last_exit_age() {
  local t
  t="$(grep " exit $1 rc=" "$EV" 2>/dev/null | tail -1 | sed 's/^\[\([^]]*\)\].*/\1/')"
  [ -z "$t" ] && { echo 999999; return; }
  echo $(( $(date +%s) - $(date -d "$t" +%s) ))
}

last_lead=0
say "start (tick ${TICK}s, lead every ${LEAD_EVERY}s, max ${MAX_RESUMES} starts/card/day)"
while true; do
  if [ -e "$V3/DONE" ]; then say "DONE present; exiting"; exit 0; fi
  if [ -e "$ROOT/.orchestration/STOP" ] || [ -e "$V3/STOP" ]; then sleep "$TICK"; continue; fi
  date -Is > "$V3/supervisor.heartbeat"
  review=0
  for c in $(workers); do
    s="$(state "$c")"
    [ "$s" = "review" ] && review=1
    alive "$c" && continue
    nudge=""
    case "$s" in
      done|blocked|paused) continue ;;
      review)
        merged "$c" || continue
        nudge="The lead merged your branch into main, so your review is over. Set State: running in status.md, run \`git merge main\` in your worktree, read your inbox, and continue with the next slice of your card." ;;
    esac
    [ "$(starts_today "$c")" -ge "$MAX_RESUMES" ] && continue
    [ "$(last_exit_age "$c")" -lt "$BACKOFF" ] && [ -z "$nudge" ] && continue
    "$TEAM/launch.sh" "$c" "$nudge"
  done
  if [ -z "${NO_LEAD:-}" ] && ! alive lead; then
    now=$(date +%s)
    due=$(( now - last_lead >= LEAD_EVERY ))
    early=$(( review == 1 && now - last_lead >= 600 ))
    if { [ "$due" = 1 ] || [ "$early" = 1 ]; } && [ "$(starts_today lead)" -lt "$MAX_LEAD" ]; then
      "$TEAM/launch.sh" lead "Lead loop: run one full iteration of .orchestration/v3/LEAD.md now (heartbeat, inboxes, review and merge cards in review after running their gates and a short human pass yourself, unblock, hardware schedule, ACCEPTANCE.md, STATUS.md). Then end your turn; the supervisor calls you again."
      last_lead=$now
    fi
  fi
  sleep "$TICK"
done
