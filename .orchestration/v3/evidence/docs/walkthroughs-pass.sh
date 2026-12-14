#!/usr/bin/env bash
# The docs card's final pass: every walkthrough script again, each in its own fresh `bash -l`, through the team's tt.
# Output in pass/<script>.txt. Read-only on served models; CPU for train/sim/datasets; nothing serves or stops.
set -u
D=~/tacit/.orchestration/v3/evidence/docs
rm -rf /tmp/docs-data/droid-bag /tmp/docs-data/droid-v21 /tmp/docs-data/svla_so101_pickplace-mcap
echo "# pass start $(date -u)"
for s in w1-read w1-obs w1-serve-dry w1-bench w2-run-read w3-stacks-read w3b-stack-dry-run w4-demo-read w5-datasets \
         w6-train-sim w6b-sim w6c-bridge; do
  echo "== $s $(date -u +%H:%M:%SZ)"
  (cd ~ && env -i HOME="$HOME" USER="$USER" TERM=xterm-256color bash -l "$D/$s.sh" > "$D/pass/$s.txt" 2>&1)
  echo "   exits: $(grep -o '^\[exit [0-9]*\]' "$D/pass/$s.txt" | tr '\n' ' ')"
done
echo "# pass end $(date -u)"
