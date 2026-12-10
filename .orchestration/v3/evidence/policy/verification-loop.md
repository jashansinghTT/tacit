# Verification report: policy slice 1 (DEVSTACK-681, 682, 683, 684)

ECC verification-loop, run on v3/policy in ~/tacit-wt/v3-policy with its own .venv (Python 3.12.14). Times UTC.

```
VERIFICATION REPORT
==================

Build:     PASS   compileall of the new modules; `tt-robotics --version` 0.11 s; importing cli.policy adds 11 µs
                  and nothing heavy (httpx comes from the existing cli.client); schemas regenerate identical
                  (`python -m tt_robotics.robotics.policy.contract` exit 0)
Types:     NOT PERFORMED  the repository configures no Python type checker (no pyright/mypy config or dependency)
Lint:      PASS   ruff 0.17.7 on the new code: no E/F findings; left by choice: B008 (Typer's Option defaults, the
                  codebase's idiom), RUF100 (the codebase's `noqa: N802` style), PYI034 (Load.__enter__ returns Load)
Tests:     PASS   at aadde51 (main 640f288 merged), own .venv, 19:30-19:38 UTC, three separate calls:
                  backend/tests 359 passed, 1 skipped; tests/contract 91 passed; sim/tests 174 passed, 6 skipped
                  (test_policy.py: 51 tests; sim test_serve.py: +2). Baseline at 33b1ec4 with the same venv:
                  backend 242 passed 1 skipped (+ the SPDX test, which needs a git checkout), contract 90, sim 172
                  passed 6 skipped. No regressions.
Security:  PASS   no secrets or tokens in the diff or fixtures; no shell=True/eval/exec in the library; the API writes
                  observations under DATA/policy/observations named by their sha256 (no user-chosen paths); the curl
                  quotes URL and path with shlex; the policy server is only ever called on the URL given
Diff:      19 files + tests/fixtures/policy (main...HEAD at aadde51): backend/tt_robotics/robotics/policy/*, cli/policy.py,
           backend/tests/test_policy.py, sim/tt_robotics_sim/serve.py, sim/tests/test_serve.py, docs/POLICY-SERVER.md,
           schemas/policy-server/*; no .orchestration file, app.py untouched, cli/__init__.py identical to main

Overall:   READY for review
Target:    VERIFIED on this QuietBox 2 (tt 1.3.0b1, tt-model d121c50, chip 3): X-VLA served through
           `tt-robotics serve`, spec/check/bench and the pasted curl against it (bundles-on-qb2.md, 68x-human.md);
           GR00T N1.6/N1.7: FAILED to start (bundle-side, evidence in bundles-on-qb2.md)
Next permitted step: lead's review; publishing the contract and the X-VLA patch is the user's (Needs you)
```

Coverage was not measured: pytest-cov is not in the dev dependencies.
