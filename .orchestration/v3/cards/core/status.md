# Status: core

State: running
Updated: 2026-12-10 19:46 UTC

## Works

- On main: slice 1 (675: layout, `list`, GET /models), slice 2 (676: `serve`, `jobs.run_command`, POST /serve),
  slice 3 (677: `status`, `stop NAME`, `logs NAME` and their API) with follow-ups (4b94092).
- Vision co-host restarted (D28, 19:21Z) and checked healthy for policy's capped load run (19:29:53Z).
- On `v3/core`, not yet in review (slice 4, steps 5-6 in progress):
  - `e7d0781` roles do not depend on the catalog copy (lead's 19:31Z finding): a co-host member's role is its own
    (S2 Pro, MiniMax Music 3: none; Whisper: perception); perception bundles from the recipe; policies from tt's
    catalog, read once (20 s max) when no copy exists, else the known ids. Test with and without the copy; live:
    same roles both runs (4.0 s with the one catalog read, then 1.5 s).
  - `2b583a4` stacks: `serve --stack`, `stop --stack`, `status --stack`, GET /api/robotics/stacks, POST /serve and
    /stop with `stack` as jobs; `stacks/reference.yaml` (vision, speech, llm on chips 0-2) and
    `stacks/policy-perception.yaml` (vision co-host + X-VLA, no language model). Reuse what runs on its chips,
    refuse a held chip by name, start the rest with one `tt-model deploy up` (rollback / `--keep-going` are
    tt-model's), exit 0 only when every endpoint answers, `stop --stack` stops only what the stack started.
    tt-model lookup per D16 (exit 7 when it has no deploy). Stacks ship in the wheel (hatch_build.py + sdist list:
    asked the lead 19:37Z). 19 tests (fake tt-model deploy + fake docker).
  - Live, nothing started or stopped (19:45Z): `serve --stack policy-perception` reused vision (chip 0) and X-VLA
    (chip 3), every endpoint answered, exit 0; a scratch stack asking for GR00T N1.6 on chip 3 was refused by name
    ("chip 3 is held by tt-model-xvla-base-p150-default (changh95/xvla-base-p150)"), nothing started, exit 1;
    `status --stack reference|policy-perception` lists instances with chips, ports, endpoints and health (674.4).
  - Backend 330 passed / 1 skipped, contract 91 (before the last card-wording fix; stacks tests 19/19 after it).

## Next

1. Step 5: `demo up/down` on `stacks/reference.yaml` through `robotics.stacks` (reuse, held-chip refusal, rollback of
   only what it started, optional GR00T from the recipe only when asked, the app, "already running"); recipe
   takes model/chips/port/profile from the stack file; recognise both container names (deploy's
   `….<instance>` and the running stack's old names); output says reference app and the non-commercial models;
   remove `deploy/stack.sh`, `pull-models.sh`, `stack.yaml`, hard-coded paths; docs/LIFECYCLE.md; CONTRACT 4.
2. D29 proofs that need no cold stop (second `demo up` says already running live; rollback/down-only-mine on fakes),
   then review. The cold `demo down`/`up` once through tt after this evening's chip-3 work.
3. Watch policy's capped load run on the vision co-host when they start it.

## Blockers

None.

## For the lead

- The CONTRACT 4 example stack is `stacks/policy-perception.yaml` (X-VLA, the policy that serves here), not
  `gr00t-perception.yaml` (GR00T stalls at load on this box, D22); ACCEPTANCE 674.2 names the old file. The
  comments in it show the GR00T swap and how to add a language model.
- Packaging: two lines outside my scope (hatch_build.py ASSETS, pyproject sdist list) so `stacks/` ships; asked
  19:37Z, in 2b583a4.

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
- tt-cohost's owner: a co-host can wedge under bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`).
