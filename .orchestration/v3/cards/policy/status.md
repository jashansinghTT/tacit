# Status: policy

State: running
Updated: 2026-12-10 18:53 UTC

## Works

On v3/policy (d787916..e89cd3c): contract + JSON Schemas + docs/POLICY-SERVER.md; fixtures for the four Hub bundles
(derived, labelled); reference server on the contract; spec (incl. --recorded), check (--observation, --print,
--record, --recorded), bench (quiet, --rate, --execute, --control-hz, --load), API router robotics/policy/api.py;
X-VLA contract patch in evidence (device-free check of the patched server: contract full, passes).

Suites with my own .venv (copied from core's: same pinned versions; editable re-pointed here):
- backend/tests 287 passed, 1 skipped; tests/contract 90 passed; sim/tests 174 passed, 6 skipped (18:41-18:45 UTC).
- Baseline at 33b1ec4, same venv: backend 242 passed 1 skipped (+ the SPDX test, which needs a git checkout and
  passes in one), contract 90, sim 172 passed 6 skipped. No regressions; +44 backend tests (test_policy.py now 45),
  +2 sim tests.

Human pass so far (fresh bash -l, evidence/policy/human-pass-raw.txt): help shows the Integrate panel; spec with no
policy -> card pointing to serve (682.3); spec/check/bench on the CPU reference server; the --print curl pasted
works (683.3); wrong observations fail naming images.wrist_image_left, images.exterior_image_1_left[i],
state.joint_position, state.obs, nothing sent (683.2); check --recorded passes for all four bundles (681.3), spec
--recorded shows N1.5/N1.6 1 camera x 1 frame / 16, N1.7 2 cameras x 2 frames [t-15, t] / 40 (682.1, recorded).

Chip 3: GR00T N1.7 (hung since 01:49Z) and GR00T N1.6 (stalled at "Loading pipeline", 20 min, spinning in kernel
time) both stopped through tt; details in evidence/policy/bundles-on-qb2.md. X-VLA and N1.5 pulled (no chip).
Chip 3 is lent to train (v3 D24) until 19:00 UTC.

## Next

1. 19:00: chip 3 back -> tt serve changh95/xvla-base-p150 --device-id 3 --port 21030 --yes; then spec/check/bench,
   record fixtures (check --record), test the X-VLA patch's request against the real server, three quiet benches,
   bench --load (ask the lead for the window: the vision co-host on chip 0 answers on 21000-21003).
2. If X-VLA does not start: N1.5 the same way (stop through tt within 20 min of a stall).
3. Then evidence: <ticket>-human.md for 681-684, verification-loop report, handoff.md, State: review.

## Blockers

None.

## For the lead

- cli/__init__.py: my 3-line registration block is for local testing; drop it for core's list at merge (v3 D20).
- api.py's check/bench need core's jobs.run_command(argv, kind); 501 without it in my branch (tests fake it).
- Pre-existing bug (reported): pre-rename checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.

## Needs the user

- Hyunggi Chang: GR00T N1.6 and N1.7 both stall at load on this box (evidence/policy/bundles-on-qb2.md); the X-VLA
  contract patch to review and publish (evidence/policy/xvla-contract.patch); agreeing the contract (681.1) and
  publishing it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4,
  evidence/policy/tt-model-check.md).
