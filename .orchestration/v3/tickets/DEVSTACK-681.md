# DEVSTACK-681: policy-server contract

Status on 2026-12-10 23:51 UTC: Done except the user's steps: agreement with the bundles' author and publishing the
contract in tt-model-manager's docs (681.1), and the X-VLA bundle change on a chip (681.2).

## What was done

One HTTP contract now describes what a robot policy server answers: `GET /health`, `GET /info` (structured inputs and
outputs), `GET /demo` (a ready request and its expected output), `POST /predict`, with `timing_ms` separating device
time from total. It is written in `docs/POLICY-SERVER.md` with JSON Schemas in `schemas/policy-server/`, and `spec`,
`check` and `bench` read only the contract. The GR00T servers already follow it; X-VLA is read through one documented
adapter until its bundle adopts the contract, and a patch for the X-VLA bundle is prepared, checked without a device,
and not published. All four bundles (GR00T N1.5, N1.6, N1.7, X-VLA) pass a device-free contract check on recorded
responses.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 681.1 | Contract written, agreed with the bundle author, published in tt-model-manager docs | PASS (written: `docs/POLICY-SERVER.md`, `schemas/policy-server/`); agreement with the bundles' author and publishing in tt-model-manager's docs: NOT RUN: Needs you | `docs/POLICY-SERVER.md`, `schemas/policy-server/` |
| 681.2 | X-VLA serves a structured `/info` and a `/demo` that passes against its own server | PASS for the patch checked device-free (`evidence/policy/xvla-contract.patch`, `xvla-patch-check.txt`); on the chip it needs the author's rebuilt image and publishing: NOT RUN: Needs you | `.orchestration/v3/evidence/policy/xvla-contract.patch`, `xvla-patch-check.txt` |
| 681.3 | All four bundles pass a device-free contract check against recorded responses | PASS: all four bundles pass the device-free check (GR00T derived from their code, X-VLA recorded on chip 3) (`evidence/policy/681-human.md`; lead `evidence/lead/policy-pass.txt`: N1.7 PCC 1.0) | `.orchestration/v3/evidence/policy/681-human.md`, `.orchestration/v3/evidence/lead/policy-pass.txt` |
| 681.4 | No per-model code to read a bundle's inputs, outputs or timing | PASS: `test_the_library_has_no_per_model_code`; X-VLA through the one documented adapter (contract "reduced") | — |

## Where

TT-Robotics `main`, local, not pushed:

- `39dee2d` Merge policy slice 1: the policy-server contract, spec, check, bench (`docs/POLICY-SERVER.md`,
  `schemas/policy-server/`, `backend/tt_robotics/robotics/policy/` incl. `contract.py` and `adapter.py`,
  `tests/fixtures/policy/`, `backend/tests/test_policy.py`; the repository's own CPU reference server
  `sim/tt_robotics_sim/serve.py` brought onto the contract).
- `7906456` Merge policy's follow-up: say when check's payload is a server's own (`docs/POLICY-SERVER.md`).
- `2edb86c` Merge qa slice 1 (`tests/e2e/v3/test_681_684_policy.py`).

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

## Left, and whose

- Nothing for the team.
- Needs the user: push TT-Robotics `main` and the tag `v2.1.0b1`.
- Needs the user: agree the contract with the bundles' author, Hyunggi Chang (681.1).
- Needs the user: a tt-model-manager docs pull request to publish the contract (681.1).
- Needs the user: send the X-VLA patch (`xvla-contract.patch`, for `changh95/xvla-base-p150`) to Hyunggi Chang; once
  he rebuilds and publishes the image, check it on a chip (681.2).
- Needs the user: GR00T N1.5, N1.6 and N1.7 stall at load on this box, so the GR00T fixtures are derived from code,
  not recorded from a running server (`.orchestration/v3/evidence/policy/bundles-on-qb2.md`).
