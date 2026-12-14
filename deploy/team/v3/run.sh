#!/usr/bin/env bash
# Run (or resume) one TT-Robotics v3 team session as a headless Claude Code session.
#   run.sh <card> [message]   first run sends the card prompt (deploy/team/v3/prompts/<card>.md);
#                             later runs resume the same session with [message] (or a nudge).
# Cards and their working trees:
#   lead  -> ~/tacit (main, the only integrator)
#   cli   -> ~/tt-cli-wt/robotics (tt-cli branch jashan/tt-robotics)
#   other -> ~/tacit-wt/v3-<card> (branch v3/<card>)
set -uo pipefail
card="${1:?usage: run.sh <card> [message]}"; shift || true
msg="${1:-}"
ROOT="$HOME/tacit"
V3="$ROOT/.orchestration/v3"
cdir="$V3/cards/$card"
logdir="$ROOT/logs/team-v3"
mkdir -p "$cdir" "$logdir"

case "$card" in
  lead) wt="$ROOT" ;;
  cli)  wt="$HOME/tt-cli-wt/robotics" ;;
  *)    wt="$HOME/tacit-wt/v3-$card" ;;
esac
[ -d "$wt" ] || { echo "[$(date -Is)] no worktree $wt for $card" >> "$logdir/events.log"; exit 3; }

# Node 24, the team's tt, uv and claude.
# shellcheck source=/dev/null
[ -f "$V3/env.sh" ] && . "$V3/env.sh"
export PATH="$PATH:$HOME/.local/bin"

sid_file="$cdir/session_id"
log="$logdir/$card.jsonl"
dirs=("$ROOT" "$HOME/tacit-wt" "$HOME/tt-cli" "$HOME/tt-cli-wt" "$HOME/tt-model-manager" "$HOME/.cache/tt-model"
      "$HOME/.local/share/tt-robotics-v3" "$HOME/.local/share/tenstorrent" "$HOME/.tt-robotics" "$HOME/.tacit")
common=(--permission-mode auto --output-format stream-json --verbose)
for d in "${dirs[@]}"; do [ -d "$d" ] && common+=(--add-dir "$d"); done

echo $$ > "$cdir/pid"
trap 'rm -f "$cdir/pid"' EXIT
cd "$wt"
if [ ! -s "$sid_file" ]; then
  sid="$(python3 -c 'import uuid; print(uuid.uuid4())')"
  echo "$sid" > "$sid_file"
  prompt="$(cat "$ROOT/deploy/team/v3/prompts/$card.md")"
  echo "[$(date -Is)] start $card session $sid" >> "$logdir/events.log"
  claude -p "$prompt" --session-id "$sid" -n "tt-robotics-v3-$card" "${common[@]}" >> "$log" 2>&1
else
  sid="$(cat "$sid_file")"
  [ -z "$msg" ] && msg="Continue your card from where you left off. Re-read your card's task.md and status.md (and .orchestration/v3/PLAN.md if anything is unclear), check what the lead wrote to you in inbox.md, then keep going until your merge gate is met. Keep status.md true."
  echo "[$(date -Is)] resume $card session $sid" >> "$logdir/events.log"
  claude -p "$msg" --resume "$sid" "${common[@]}" >> "$log" 2>&1
fi
rc=$?
echo "[$(date -Is)] exit $card rc=$rc" >> "$logdir/events.log"
exit $rc
