# Status: policy

State: running
Updated: 2026-12-10 17:46 UTC

## Works

- Read CLAUDE.md, PLAN, DECISIONS (incl. D16), CONTRACT, ACCEPTANCE, LEAD, task.md, inbox (empty).
- Bundle server code (no weights) fetched to ~/.cache/tt-robotics-v3/policy/bundles at the Hub revisions:
  N1.5 a6a958d2, N1.6 5fc9e2d5, N1.7 b721b26d, xvla-base 65eed418. The three GR00T versions run one server
  (gr00t_p150, identical routes); X-VLA differs as the ticket says (list of images, flat state, [30x20] raw actions,
  prose /info, no /demo, /reset, timing_ms.inference).

## Next

1. Worktree venv (slow: three team installs share a ~60 KB/s PyPI link; reinstalling pinned to the uv cache), then
   baseline suite counts.
2. Step 1 (681): contract as pydantic models in robotics/policy/contract.py with the JSON Schemas generated from them
   (a test fails on drift), docs/POLICY-SERVER.md, fixtures for the four bundles (derived from their code, labelled),
   check --recorded, the X-VLA adapter and the bundle patch.
3. Chip 3: stop the hung GR00T N1.7 through tt at the hardware step (step 6).

## Blockers

None.

## For the lead

Nothing yet.

## Needs the user

Nothing yet.
