# Status: core

State: review
Updated: 2026-12-10 18:18 UTC

## Works

- Slice 1 (DEVSTACK-675) on `v3/core` 563b34f, in review: the command layout (Run / Train / Integrate / Simulate /
  Adapt / Reference app; `demo …` for the reference app; hidden aliases with one stderr line; `ui`; `logs JOB`;
  renderer writes `tt robotics …`) and `tt robotics list` + GET /api/robotics/models. Handoff: `handoff.md`.
- Suites (worktree venv): backend 272 passed / 1 skipped (baseline 33b1ec4: 243 / 1), contract 91 passed (baseline
  90); each of the two commits green alone; web tsc/eslint/vitest src/lib 0/0/42 passed.
- Human pass 18:16Z from `bash -l` (`evidence/core/675-human.{sh,txt,md}`): 11 rows on this box (6 policies incl.
  GR00T N1.5-1.7, X-VLA, RLDX; 5 perception), 11/11 identical to `tt model list`, list 3.2 s via `--hw p300x2`.
- Worktree venv: v2-qa's site-packages copied in, then `uv pip install -c <v2-qa freeze> -e '.[robot]' pytest …`
  (only pyzmq downloaded); fastapi 0.165.0 / opentelemetry-api 1.45.2 as in v2-qa (all suites pass with them).

## Next

When the lead sends slice 1 back to running (or merges it):
1. Step 3, `serve MODEL` (676): exec `tt serve` with tt's flags and `--device` (v3 D17), confirmation from tt,
   next steps; `jobs.run_command(argv, kind)` with exactly that signature (policy waits on it; tell the lead when it
   lands); POST /api/robotics/serve per ui's IA (409 confirm_required / already_running, job kinds serve/stop).
2. Step 4, `status`/`stop`/`logs NAME` (677): health by probing each endpoint (never docker's health field), busy
   via a persisted last-ok time; GET /status and /logs/{name} shapes from ui's IA.
3. Steps 5-6: demo on `stacks/reference.yaml`, `serve --stack`, GET /api/robotics/stacks; tt-model lookup per D16.

## Blockers

None.

## For the lead

- Decisions in this slice (CONTRACT 1-3 updated, you committed them): verb order owned by `cli.OrderedGroup`; no
  `demo logs` (top-level `logs JOB` serves every job); the env bridge is `demo sim`; `tacit <taken verb>` maps to
  `demo`; under tt the usage line says `tt robotics`.
- Out of my scope, still saying `tt tacit …`: sim/ messages, docs/*.md other than LIFECYCLE, tests/e2e/v2, web pages
  (details in handoff.md). ui has the 4 mock-e2e lines that change with commands.ts.

## Needs the user

- tt-cli: `tt model list` (without `--hw`/`--all`) and maybe `tt serve` run `tt-smi -s` with no timeout; it hung in
  the driver here for 45+ min while GR00T N1.7 was stuck. Worth an issue on tt-cli (TT-Robotics passes `--hw`).
