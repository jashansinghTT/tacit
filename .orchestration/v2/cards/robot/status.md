# Status: robot
State: running
Updated: 2026-11-30T21:06:24+00:00

## Works
- M1 and M2 merged on main (M2: a0124f4). Branch v2/robot fast-forwarded to main 548828f.
- M2 results (evidence/robot/m2.md): test-ood sort2 59/100 vs expert 97/100, kit3 76/100 vs 91/100; MCAP round trip
  on the full gate dataset; 30-minute soak 0 errors; SIM_CARD.md (MuJoCo 4.0.1).

## Next
- M3 started 21:0x, in this order: ZeroMQ bridge + loopback test, human-demonstration export, Isaac scripts,
  GR00T reported not run (DECISIONS 37), evidence/robot/m3.md.
- M3 plan, scoped by DECISIONS 37:
  - GR00T paired 50-episode baseline and the open-loop action check: reported in m3 evidence and SIM_CARD.md as
    "not run: GR00T's bundle does not boot on this box (DECISIONS 37)"; the code path and its tests stay
    (live tests skipped); no chip time is used.
  - Human-demonstration export (S0): the expert's own motion (wrist path, hand keypoints, gaze, steps) as LeRobot
    and ROS 2 MCAP, refused without consent.motion_data (people.require_consent), video only with consent.video.
  - ZeroMQ environment bridge (JSON header + float32 buffers, reset/step/close) with the loopback equality test
    (remote episode == in-process, bit for bit), timeout and remote-error tests; tacit sim serve/check verbs.
  - sim/scripts/isaac_env_server.py and isaac_eval_client.py, headed "not run: no GPU".
- The 20:38 note (stale sim/uv.lock, root uv.lock) is handled: sim/uv.lock re-locked to MuJoCo 4.0.1 with the
  onnx/mcap packages and committed in 57878e2; the root uv.lock is gone.

## Blockers
None.

## For the lead
- Review/merge M2 at 2be9845. The root pyproject.toml change is the one mujoco line under DECISIONS 36.
  An untracked root uv.lock appeared in my worktree earlier (not mine; not committed).

## Needs the user
