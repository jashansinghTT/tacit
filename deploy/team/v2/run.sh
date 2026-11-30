#!/usr/bin/env bash
# Run (or resume) one Tacit v2 team session as a headless Claude Code session.
#   run.sh <card> [message]   first run sends the card prompt (deploy/team/v2/prompts/<card>.md);
#                             later runs resume the same session with [message] (or a nudge).
# Cards and their working trees:
#   lead  -> ~/tacit (main, the only integrator)
#   cli   -> ~/tt-cli-wt (parent of its tt-cli worktrees, one per branch)
#   other -> ~/tacit-wt/v2-<card> (branch v2/<card>)
set -uo pipefail
card="${1:?usage: run.sh <card> [message]}"; shift || true
msg="${1:-}"
ROOT="$HOME/tacit"
V2="$ROOT/.orchestration/v2"
cdir="$V2/cards/$card"
logdir="$ROOT/logs/team-v2"
mkdir -p "$cdir" "$logdir"

case "$card" in
  lead) wt="$ROOT" ;;
  cli)  wt="$HOME/tt-cli-wt" ;;
  *)    wt="$HOME/tacit-wt/v2-$card" ;;
esac
[ -d "$wt" ] || { echo "[$(date -Is)] no worktree $wt for $card" >> "$logdir/events.log"; exit 3; }

# Node 24, local tt builds, the cohost-capable tt-model (env.sh), uv and claude.
# shellcheck source=/dev/null
[ -f "$V2/env.sh" ] && . "$V2/env.sh"
export PATH="$PATH:$HOME/.local/bin"

sid_file="$cdir/session_id"
log="$logdir/$card.jsonl"
dirs=("$ROOT" "$HOME/tacit-wt" "$HOME/tt-cli" "$HOME/tt-cli-wt" "$HOME/tt-model-manager" "$HOME/.cache/tt-model")
common=(--permission-mode auto --output-format stream-json --verbose)
for d in "${dirs[@]}"; do [ -d "$d" ] && common+=(--add-dir "$d"); done

echo $$ > "$cdir/pid"
trap 'rm -f "$cdir/pid"' EXIT
cd "$wt"
if [ ! -s "$sid_file" ]; then
  sid="$(python3 -c 'import uuid; print(uuid.uuid4())')"
  echo "$sid" > "$sid_file"
  prompt="$(cat "$ROOT/deploy/team/v2/prompts/$card.md")"
  echo "[$(date -Is)] start $card session $sid" >> "$logdir/events.log"
  claude -p "$prompt" --session-id "$sid" -n "tacit-v2-$card" "${common[@]}" >> "$log" 2>&1
else
  sid="$(cat "$sid_file")"
  [ -z "$msg" ] && msg="Continue your card from where you left off. Re-read your card's task.md and status.md (and .orchestration/v2/PLAN.md if anything is unclear), check what the lead wrote to you, then keep going until your merge gate is met. Keep status.md true."
  echo "[$(date -Is)] resume $card session $sid" >> "$logdir/events.log"
  claude -p "$msg" --resume "$sid" "${common[@]}" >> "$log" 2>&1
fi
rc=$?
echo "[$(date -Is)] exit $card rc=$rc" >> "$logdir/events.log"
exit $rc
