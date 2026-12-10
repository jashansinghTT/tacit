# Verification report: data slice 1 (DEVSTACK-686)

ECC verification-loop on v3/data at 8b1d6bb (main 1af337a merged) in ~/tacit-wt/v3-data with its own .venv
(Python 3.12.14, fastapi 0.165.0, opentelemetry-api 1.45.3 as main's venv). 2026-12-10, times UTC.

```
VERIFICATION REPORT
==================

Build:     PASS   the package imports; `tt-robotics --version` 0.10 s (cli/adapt.py imports nothing heavy at import time);
                  the API routes mount through core's robotics.api.routers() (app.py untouched); make.py regenerates
                  fixtures whose layout equals the committed ones (test_the_fixtures_are_what_make_py_writes)
Types:     NOT PERFORMED  the repository configures no Python type checker
Lint:      PASS   ruff 0.17.7 --isolated, E,F,W,B,I,UP,RUF at 120 columns on the new and changed files: no findings
                  except B008 (Typer's option defaults, the codebase's idiom) and RUF100 on do_GET's noqa (its style).
                  Pre-existing findings in sim/tests/test_datasets_lerobot.py, test_datasets_mcap.py and ros2.py:254
                  are not from this card.
Tests:     PASS for this card; main has 2 failures of its own. At 8b1d6bb, three separate calls, 20:31:49-20:35:58 UTC:
                  backend/tests 499 passed, 2 failed, 2 skipped; tests/contract 92 passed; sim/tests 178 passed,
                  6 skipped. The 2 failures are test_policy.py's (RunningModel gained a required `bundle` in core's
                  cdbfa89; policy's test helper omits it): identical files on main 1af337a, reported to the lead.
                  This card's tests: backend/tests/test_robotics_dataset.py 48 (reader, validate, maps, specs, convert
                  both ways, sample-and-hold, finetune plan/claim/release with a fake backend, API with a faked
                  runner, CLI exit codes 0/1/2/7, no model names in read/validate/convert); sim +3 (image features in
                  both LeRobot writers, image messages round trip). Baselines: 4b94092 backend 310+1s, contract 91,
                  sim 172+6s; 39dee2d backend 361+1s, contract 91, sim 174+6s (evidence/data/baseline-*.txt).
Security:  PASS   no secrets in the diff or fixtures; no subprocess, shell, eval or pickle in the new code; YAML read
                  with safe_load; policies are only asked GET /info (validate never sends /predict); the API takes
                  paths on this machine (absolute or ~), refuses relative ones and never overwrites (convert refuses a
                  destination that exists, 409); the fixtures are generated (flat colours, seeded noise)
Diff:      34 files (main...HEAD): backend/tt_robotics/robotics/data/{__init__,read,validate,convert,finetune,api}.py,
           backend/tt_robotics/cli/adapt.py, backend/tests/test_robotics_dataset.py, sim/tt_robotics_sim/datasets/
           {lerobot,ros2}.py (additive: image features and messages; bool flags not checked as floats),
           sim/tests (2 files), tests/fixtures/datasets (make.py, README.md, 5 datasets ~250 KB), .gitignore (+3
           lines: un-ignore the data package and the fixtures' data/ folders). No .orchestration file, app.py and
           cli/__init__.py untouched.

Overall:   READY for review
Target:    VERIFIED on this QuietBox 2 (686-human.md): validated against the X-VLA served on chip 3 (LeRobot and a ROS
           2 bag fit; mismatches named by field) and against the CPU reference policy server; the API through a real
           app and core's job runner. GR00T: through its recording only (it does not start here). Fine-tuning:
           NOT PERFORMED, no VLA fine-tuning framework exists (686.2, Q1 2027).
Next permitted step: the lead's review; the Datasets page is ui's; the walkthrough and guide (686.3-686.4) are docs'.
```

Coverage was not measured: pytest-cov is not in the dev dependencies.
