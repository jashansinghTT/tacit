#!/usr/bin/env bash
# One screen of team state: every card's state, whether its session runs, its branch head, the chip
# owners, and the last lines of the event log.   board.sh [N event lines, default 8]
ROOT="$HOME/tacit"
V3="$ROOT/.orchestration/v3"
printf '%-7s %-9s %-5s %-22s %s\n' CARD STATE LIVE UPDATED BRANCH
for d in "$V3"/cards/*/; do
  c="$(basename "$d")"
  s="$(sed -n 's/^State:[[:space:]]*//p' "$d/status.md" 2>/dev/null | head -1 | cut -c1-30)"
  u="$(sed -n 's/^Updated:[[:space:]]*//p' "$d/status.md" 2>/dev/null | head -1 | cut -c1-22)"
  live=no
  [ -s "$d/pid" ] && kill -0 "$(cat "$d/pid")" 2>/dev/null && live=yes
  case "$c" in
    lead) b="$(git -C "$ROOT" log -1 --format='main %h %s' 2>/dev/null | cut -c1-60)" ;;
    cli)  b="$(git -C "$HOME/tt-cli-wt/robotics" log -1 --format='jashan/tt-robotics %h %s' 2>/dev/null | cut -c1-60)" ;;
    *)    b="$(git -C "$HOME/tacit-wt/v3-$c" log -1 --format='v3/'"$c"' %h %s' 2>/dev/null | cut -c1-60)" ;;
  esac
  printf '%-7s %-9s %-5s %-22s %s\n' "$c" "${s:-—}" "$live" "${u:-—}" "$b"
done
echo
python3 -c "import json; h=json.load(open('$V3/board.json'))['hardware']['chips']; print('chips:', ', '.join(f'{k}={v}' for k,v in sorted(h.items())))" 2>/dev/null
echo
tail -n "${1:-8}" "$ROOT/logs/team-v3/events.log" 2>/dev/null
