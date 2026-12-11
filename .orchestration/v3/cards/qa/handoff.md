# Handoff: qa slice 2 — tests for the pages and commands that landed after slice 1, and the final pass

Review SHA: **v3/qa 585f1ae** (main 2e3d9d5 merged). Tests only; 8 commits since slice 1 (2edb86c):
a42e774 (Train, Datasets, Bench browser tests), 78e5b99 (a dataset that does not fit reads as an answer), e241236 (axe
waits for dialogs to settle), 518256b (the v2 keyboard check accepts the Robotics models menu), 60e1365 (README: leave
the serve checks out during another card's window), 4b570d2 + dd496e5 (`sim MODEL` against a CPU reference server:
smoke test, task check, the X-VLA refusal; `runs` shape), 32b81ff (the Sim tab runs `sim MODEL` and shows a refusal).

Verified on the release v2.1.0b1 (1e4a07f) in the final pass (`evidence/qa/final/README.md`): tests/e2e/v3 48 passed +
3 opt-in skipped through `tt robotics`; web/e2e/v3 24/24 light and dark; web/e2e/v2 read-only specs on :8711 84 passed,
10 skipped. ruff, eslint, tsc clean on 585f1ae; no secrets or home paths in the diff.

How to run is unchanged (tests/e2e/v3/README.md), plus `QA_SIM_POLICY_URL` for the sim tests (a CPU reference policy
server: `python -m tt_robotics_sim.serve --policy best.pt --port P`; the tests skip without it).

Final pass verdicts: SHIP (verification-loop and browser-qa). Rows confirmed on what ships: 674.2, 674.3, 674.5, 676.2,
677.3 (stacks.md as written, cold), plus earlier 679.1-679.5, 687.1; F9 closed; F15 and F16 fixed and confirmed on the release; F14 fixed in tt-cli 17a08de (read and tested by cli, not reproduced live).
