#!/usr/bin/env bash
# One screen of team state: every card's state, whether its session runs, its branch head, and
# the last lines of the event log.   board.sh [N event lines, default 8]
ROOT="$HOME/tacit"
V2="$ROOT/.orchestration/v2"
printf '%-8s %-10s %-6s %-26s %s\n' CARD STATE LIVE UPDATED BRANCH
for d in "$V2"/cards/*/; do
  c="$(basename "$d")"
  s="$(sed -n 's/^State:[[:space:]]*//p' "$d/status.md" 2>/dev/null | head -1 | cut -c1-40)"
  u="$(sed -n 's/^Updated:[[:space:]]*//p' "$d/status.md" 2>/dev/null | head -1)"
  live=no
  [ -s "$d/pid" ] && kill -0 "$(cat "$d/pid")" 2>/dev/null && live=yes
  case "$c" in
    lead) b="$(git -C "$ROOT" log -1 --format='main %h %s' 2>/dev/null | cut -c1-60)" ;;
    cli)  b="$(for w in "$HOME"/tt-cli-wt/*/; do git -C "$w" log -1 --format="$(basename "$w") %h" 2>/dev/null; done | tr '\n' ' ' | cut -c1-60)" ;;
    *)    b="$(git -C "$HOME/tacit-wt/v2-$c" log -1 --format='v2/'"$c"' %h %s' 2>/dev/null | cut -c1-60)" ;;
  esac
  printf '%-8s %-10s %-6s %-26s %s\n' "$c" "${s:-—}" "$live" "${u:-—}" "$b"
done
echo
tail -n "${1:-8}" "$ROOT/logs/team-v2/events.log" 2>/dev/null
