source ~/tacit/.orchestration/v3/env.sh
export TT_ROBOTICS_FRONTEND=tt TT_ROBOTICS_TT=$(command -v tt)
R=~/tacit-wt/v3-data/.venv/bin/tt-robotics
F=~/tacit-wt/v3-data/tests/fixtures/datasets
cd /tmp/lead-ui/data
echo "== $(date -u +%H:%M:%SZ) dataset validate lerobot-v3-xvla --model xvla-base-p150 (served X-VLA, read-only /info)"; $R dataset validate $F/lerobot-v3-xvla --model xvla-base-p150 2>&1 | tail -14; echo "rc=${PIPESTATUS[0]}"
echo "== dataset validate lerobot-v21-mismatch --model xvla-base-p150 (expect field errors, exit 1)"; $R dataset validate $F/lerobot-v21-mismatch --model xvla-base-p150 > m.txt 2>&1; rc=$?; tail -14 m.txt; echo "rc=$rc"
echo "== dataset validate ros2-mismatch.mcap --model xvla-base-p150"; $R dataset validate $F/ros2-mismatch.mcap --model xvla-base-p150 > r.txt 2>&1; rc=$?; tail -10 r.txt; echo "rc=$rc"
echo "== dataset convert ros2-droid --to lerobot --out /tmp/lead-ui/data/droid-lerobot"; $R dataset convert $F/ros2-droid --to lerobot --out /tmp/lead-ui/data/droid-lerobot 2>&1 | tail -8; ls /tmp/lead-ui/data/droid-lerobot | head
echo "== finetune --list"; $R finetune --list 2>&1 | head -16
echo "== finetune xvla-base-p150 --dataset lerobot-v3-xvla (expect exit 7, honest)"; $R finetune xvla-base-p150 --dataset $F/lerobot-v3-xvla > f.txt 2>&1; rc=$?; tail -10 f.txt; echo "rc=$rc"
echo "== done $(date -u +%H:%M:%SZ)"
