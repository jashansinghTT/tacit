# DEVSTACK-682: `tt robotics spec`

Status on 2026-12-10 23:51 UTC: Done except a run on a served GR00T (682.1), which does not start on this box (the
bundles' author).

## What was done

`tt robotics spec` tells a developer what a served policy expects and returns: cameras, frames, image sizes, state,
instruction, action groups and horizon. It reads only the policy-server contract (DEVSTACK-681), so there is no
per-version GR00T code. On the recorded `/info` of each GR00T version it gives the right answer (1 camera and a
horizon of 16 for N1.5 and N1.6; 2 cameras x 2 frames and a horizon of 40 for N1.7); on this box it was used on the
served X-VLA. With no policy running it says so and points to `tt robotics serve`. `--json` is stable and documented,
and the web UI shows the same spec on a running policy's page. After `spec --recorded DIR` the suggested next step is
now a check command that works, `tt robotics check --recorded DIR` (qa F15).

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 682.1 | With N1.5, N1.6 or N1.7 served, the right cameras, state, actions and horizon (1 camera/16 for N1.5-1.6; 2 cameras x 2 frames/40 for N1.7) | PASS on recorded `/info` for N1.5, N1.6, N1.7 (1 camera/16; 2 cameras x 2 frames/40); a served GR00T: NOT RUN, N1.6 and N1.7 stall at load here (`evidence/policy/682-human.md`, `bundles-on-qb2.md`) | `.orchestration/v3/evidence/policy/682-human.md`, `bundles-on-qb2.md` |
| 682.2 | `--json` stable and documented | PASS (`evidence/policy/682-human.md`; `--json` documented in `docs/POLICY-SERVER.md`) | `.orchestration/v3/evidence/policy/682-human.md`, `docs/POLICY-SERVER.md` |
| 682.3 | No policy running → says so and points to `tt robotics serve` | PASS (`evidence/policy/human-pass-raw.txt` 18:43:57) | `.orchestration/v3/evidence/policy/human-pass-raw.txt` |
| 682.4 | No per-version GR00T code | PASS (no per-version code; drift and per-model tests) | — |
| 682.5 | Tests use recorded `/info` from each bundle | PASS (tests on recorded `/info` of each bundle) | — |
| 682.UI | Spec tab of a running policy | PASS: the served X-VLA's spec on its page, on the real API (ui 19:59, policy 20:18; `evidence/ui/682-ui-real-spec-xvla-light.png`); main 89bec1f | `.orchestration/v3/evidence/ui/682-ui-real-spec-xvla-light.png` |

## Where

TT-Robotics `main`, local, not pushed:

- `39dee2d` Merge policy slice 1: the policy-server contract, spec, check, bench
  (`backend/tt_robotics/robotics/policy/spec.py`, `backend/tt_robotics/cli/policy.py`, `backend/tests/test_policy.py`,
  `tests/fixtures/policy/`).
- `a729af3` Merge ui step 1 (`web/src/components/robotics/SpecTab.tsx`, on the mock).
- `89bec1f` Merge ui step 2: Train, Datasets and a running model's tools (the Spec tab on the real API).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_681_684_policy.py`).
- `be98b71` Merge policy: suggest a check command that works after a recorded spec (qa F15;
  `backend/tt_robotics/cli/policy.py`, `backend/tests/test_policy.py`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
- Needs the user: no GR00T serves on this box (N1.5, N1.6 and N1.7 stall at load); raise it with Hyunggi Chang
  (`.orchestration/v3/evidence/policy/bundles-on-qb2.md`). When one serves, `tt robotics spec` can be run on it live.
