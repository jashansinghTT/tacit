# Status: qa

State: review
Updated: 2026-12-10 21:17 UTC

## Works

- **Slice 1 in review, now at v3/qa 7099f75** (= 64b6c6c + main ca88326 merged + the 686 tests; tests only,
  handoff.md). 64b6c6c is still a valid gate if the lead already started on it.
- Lead's 21:15 message acted on: main ca88326 merged (553843a). F1 verified fixed: the team's `tt robotics` is
  2.0.0b2 (2c3f153) and shows all 14 verbs in Run, Train, Integrate, Simulate, Adapt, Reference app (675.1 now PASS
  through the forwarder, raw/qa-675.1-refreshed.txt). Through `tt robotics` itself: test_cli, 675, 676: 14 passed,
  no "not landed" left (21:15 UTC).
- 686 as a new user through `tt robotics` (evidence/qa/686.md): LeRobot and ROS 2 fixtures validate against
  GR00T N1.7's recorded spec (fit: exit 0; mismatch: every field named, exit 1), convert ROS 2 → LeRobot then
  validates, finetune --list and finetune exit 7 with why/needs/meanwhile, the API's validate job and GET /finetune.
  New tests/e2e/v3/test_686_dataset_finetune.py: 7 passed (21:17 UTC).
- Earlier: tests/e2e/v3 37/37 on main's CLI + :8760; web/e2e/v3 12/16 (F2, F3 are ui's); findings F1-F9
  (evidence/qa/findings.md; F1 fixed).
- qa's app on :8760 restarted on main ca88326 code (pid 2384513, home ~/.cache/tt-robotics-qa/home-8760).

## Next

1. When train says its window is over: the whole suite through `tt robotics` (status, stacks, policy, 686 served),
   then QA_LOAD rows (677.4 busy under a held TTS request, 680.2 CPU train + sim).
2. Check the finetune card's hint `dataset validate … --model changh95/GR00T-N1.6-3B-p150` (a model not served here).
3. Re-read core's cold-cycle evidence (674.2/674.3/674.5/677.3/679.1/679.2); tests/e2e/v2 on the real app.
4. Re-test F2/F3 when ui fixes them; docs walkthrough (687.1, 679.4) when docs lands.

## Blockers

None. Off chips 0-3 during train's --take-chips window (from 21:05 UTC).

## For the lead

Review slice 1 at 7099f75 (or 64b6c6c). F2/F3 (ui) and F9 (core) open.

## Needs the user

F8 (gpt-oss image healthcheck on port 8000 while it serves on 21020) is the bundle author's.
