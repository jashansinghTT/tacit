# docs card: ECC verification loop (v3/docs 6d79662, main d7d5a30 merged)

Run 2026-12-10 22:06-22:12 UTC in `~/tacit-wt/v3-docs` with its own `.venv`.

```
VERIFICATION REPORT
==================

Build:     NOT APPLICABLE  no web or packaging change (docs, one test)
Types:     NOT APPLICABLE  the repository runs no type checker on tests
Lint:      PASS   ruff 0.17.7 --isolated, E,F,W,B,I,UP,RUF at 120 columns on backend/tests/test_docs_help.py:
                  no findings with tt_robotics as first-party (isolated mode alone reports I001 for the
                  blank line before `from tt_robotics…`, as it does for every existing test file)
Tests:     PASS   backend/tests 562 passed, 2 skipped (164 s; suite-backend.txt); tests/contract 94 passed
                  (suite-contract.txt); test_docs_help.py 26 passed, and fails on a bad flag and a bad verb
                  (checked by appending both to DEMO.md, then restored)
Security:  PASS   no tokens, keys or passwords in the diff; no /home/<user> path added to any tracked file
Diff:      17 files: docs/robotics/ (10 new), README.md, CONTRIBUTING.md, docs/DEMO.md, docs/OVERVIEW.md,
                  docs/SPEC.md, backend/tests/test_docs_help.py; nothing outside the card's scope except
                  DEMO.md and SPEC.md, where a person would otherwise type dead commands or look for removed
                  scripts (said in status.md)

Overall:   READY for review
Target:    VERIFIED on this box: every walkthrough run from a fresh bash -l through the team's tt
           (tt-robotics 2.0.0b2, release 97113de = main 2edb86c), 22:01-22:05Z, exit codes as the docs say
           (walkthroughs.md, pass/)
Next permitted step: qa follows first-steps.md (687.1) and demo.md cold (679.4); the lead merges.
```

First backend run (22:06Z) had 13 failures, all from this new worktree lacking the MediaPipe model files the backend
tests load from `data/models/` (FileNotFoundError on `hand_landmarker.task`); copied from `~/tacit/data/models/`
(ignored by git), the rerun passed. Not related to the change.
