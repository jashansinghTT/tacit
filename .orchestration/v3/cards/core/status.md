# Status: core

State: review
Updated: 2026-12-10 20:09 UTC

## Works

- On main: slice 1 (675), slice 2 (676), slice 3 (677) and follow-ups (4b94092).
- Slice 4 in review, `v3/core` **988f95c** (handoff.md): roles independent of the catalog copy (e7d0781); stacks:
  `serve/stop/status --stack`, GET /stacks, stack jobs, `stacks/reference.yaml` + `stacks/policy-perception.yaml`
  in the wheel (2b583a4, lead's OK 19:48Z); the reference app on `stacks/reference.yaml` through `tt-model deploy`
  with GR00T only `--with-optional` and the reference-app/licence wording (3d15f80); v1 deploy scripts removed and
  LIFECYCLE.md (9f859a2); one note per blocked optional group (988f95c).
- Suites on 988f95c: backend 381 passed / 1 skipped, contract 92.
- Human passes, nothing stopped or started (D29): `674-human.txt` (20:08Z: status --stack JSON; serve --stack
  reference reused all, exit 0; policy-perception refused by name: chip 3 held by GR00T N1.5); `679-noncold.txt`
  (20:05Z: demo up reused the three groups and started a scratch app; second up "already running", started [];
  down stopped only the app). Evidence: `evidence/core/674-679-human.md`.
- Policy's capped load run (19:48:18-19:49:37Z) watched: the vision co-host stayed healthy
  (`vision-watch-policy-load.txt`, 196 samples, no failure). CONTRACT 4 updated in ~/tacit.

## Next

1. After review: the cold `demo down`/`up` cycle once through tt when the lead schedules it (D29): 679.1, 679.2,
   674.2/674.3 on chips, 674.5, 677.3. If a guard refuses, stop there and report its wording.
2. Then: anything left on 706 (code) and whatever the lead routes to core.

## Blockers

None.

## For the lead

- Hard-coded `~/tt-robotics` paths and references to the removed scripts outside my scope: listed in handoff.md.
- Cold-cycle plan in handoff.md.

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
- tt-cohost's owner: a co-host can wedge under bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`).
