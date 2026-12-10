# Status: policy

State: running
Updated: 2026-12-10 18:11 UTC

## Works

Committed on v3/policy (6 commits, d787916..48904b2):
- Contract (681): pydantic models in robotics/policy/contract.py -> schemas/policy-server/*.schema.json (drift test),
  docs/POLICY-SERVER.md. Fixtures for N1.5, N1.6, N1.7, xvla-base in tests/fixtures/policy/ (derived from each
  bundle's code at pinned revisions, labelled in source.json); all four pass the device-free check
  (`tt-robotics check --recorded DIR`), X-VLA through the one documented adapter ("reduced").
- Reference server (sim serve.py) on the contract: /health status+device cpu, structured /info, /demo with the
  training framework's output, /reset, contract /predict (old {"obs"} still works), timing_ms.device labelled CPU.
- spec (682), check (683: --observation, --print curl, --record/--recorded, field-named errors incl. server
  refusals), bench (684 quiet: client/server/device p50/p95/max, control-rate formula), API router
  robotics/policy/api.py (GET spec, POST check/bench as jobs via core's jobs.run_command).
- X-VLA contract patch for the bundle author: evidence/policy/xvla-contract.patch (+ .md); device-free check of the
  patched server passes with contract "full" (xvla-patch-check.txt).
- Chip 3: hung GR00T N1.7 stopped through tt at 17:58Z (evidence/policy/chip3-n17-stop.log, bundles-on-qb2.md).
- Tests (borrowed v2-qa interpreter + PYTHONPATH, own venv still installing): backend/tests 274 passed 2 skipped
  before the bench/API commits; backend/tests/test_policy.py now 42 passed; sim tests/test_serve.py 10 passed.

## Next

1. GR00T N1.6 on chip 3: container up since 18:06:40Z, last log 18:06:48 "Loading pipeline" (running, 105% CPU).
   If no new line by ~18:27Z, stop through tt and record where it stopped; then N1.5, then X-VLA.
2. With a GR00T serving: record fixtures from it (check --record), spec/check/bench on it, three quiet bench runs.
3. bench --load (needs core's perception stack window from the lead).
4. Own .venv (PyPI ~60 KB/s; pinned to the uv cache), then the gate suites with it, human pass, verification-loop.

## Blockers

None.

## For the lead

- cli/__init__.py: my 3-line registration block stays for local testing; drop it for core's list at merge (v3 D20).
- api.py's check/bench need core's jobs.run_command(argv, kind) (returns a Job with to_dict); until then they
  answer 501 in my branch (tests fake the runner).

## Needs the user

- Hyunggi Chang: review/publish the X-VLA contract patch (evidence/policy/xvla-contract.patch); agree the contract
  (681.1) and its publication in tt-model-manager docs.
