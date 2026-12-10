# DEVSTACK-683: `tt robotics check`

Status on 2026-12-10 23:51 UTC: Done except 683.4 (`tt model check` lives in tt-model-manager: Needs the user) and a
check on a served GR00T (683.1), which does not start on this box (the bundles' author).

## What was done

`tt robotics check` sends one observation to a served policy and checks the answer: the action groups, widths and
horizon, finite values, and the timing split into client, server and device. A wrong observation (a missing camera, a
wrong state width) fails before anything is sent and names the field. `--print` gives a curl command that works when
pasted into a shell. It was run on the repository's CPU reference server and on X-VLA on chip 3. The web UI has a
Check tab that runs the check, names field errors and copies the curl. A failed check's card now suggests a command
that works when the check ran on a recording, `tt robotics check --recorded DIR` (qa F15).

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 683.1 | With a GR00T bundle served, passes and reports action shape and timing | PASS on the CPU reference server and on X-VLA (chip 3): shape and timing split client/server/device (`evidence/policy/683-human.md`, lead `evidence/lead/policy-pass.txt`); a GR00T: NOT RUN, none starts here | `.orchestration/v3/evidence/policy/683-human.md`, `.orchestration/v3/evidence/lead/policy-pass.txt` |
| 683.2 | A wrong observation (missing camera, wrong frame size, wrong state width) fails naming the field | PASS: a missing camera fails as `images.image3 missing camera`, a wrong state width as `state.state ... expected 8; got 25`, exit 1, nothing sent (`evidence/policy/683-human.md`, lead `evidence/lead/policy-pass.txt`) | `.orchestration/v3/evidence/policy/683-human.md`, `.orchestration/v3/evidence/lead/policy-pass.txt` |
| 683.3 | `--print` emits a curl command that works when pasted | PASS: the `--print` curl pasted into a shell gets X-VLA's answer (lead `evidence/lead/policy-pass.txt`) | `.orchestration/v3/evidence/lead/policy-pass.txt` |
| 683.4 | `tt model check` on a robotics bundle sends the same request | NOT RUN: `tt model check` lives in tt-model-manager/tt-cli, outside v3 D1; what it should send is written (`evidence/policy/tt-model-check.md`): Needs you | `.orchestration/v3/evidence/policy/tt-model-check.md` |
| 683.5 | Tests use recorded `/demo` and `/predict` | PASS (tests on recorded `/demo` and `/predict`) | — |
| 683.UI | Check tab: run, field errors, copy curl | PASS: a check run on the served X-VLA and its curl; a wrong observation names each field, sends nothing and no longer crashes the page (qa F2 fixed, `evidence/ui/qa-f2-f5-ui.md`, `683-ui-real-*.png`); main 89bec1f | `.orchestration/v3/evidence/ui/qa-f2-f5-ui.md`, `683-ui-real-*.png` |

## Where

TT-Robotics `main`, local, not pushed:

- `39dee2d` Merge policy slice 1: the policy-server contract, spec, check, bench
  (`backend/tt_robotics/robotics/policy/check.py`, `backend/tt_robotics/robotics/policy/client.py`,
  `backend/tt_robotics/cli/policy.py`, `backend/tests/test_policy.py`, `tests/fixtures/policy/`).
- `7906456` Merge policy's follow-up: say when check's payload is a server's own.
- `a729af3` Merge ui step 1 (`web/src/components/robotics/CheckTab.tsx`, on the mock).
- `89bec1f` Merge ui step 2 (the Check tab on the real API, qa F2 fix).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_681_684_policy.py`).
- `be98b71` Merge policy: suggest a check command that works after a recorded spec (qa F15;
  `backend/tt_robotics/cli/policy.py`, `backend/tests/test_policy.py`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
- Needs the user: a tt-model-manager change so `tt model check` on a robotics bundle sends the contract's `/demo`
  request; the request to send and how to compare it are written in
  `.orchestration/v3/evidence/policy/tt-model-check.md` (683.4).
- Needs the user: no GR00T serves on this box (N1.5, N1.6, N1.7 stall at load); raise it with Hyunggi Chang.
