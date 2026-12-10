# Status: core

State: review
Updated: 2026-12-10 20:32 UTC

## Works

- On main: slice 1 (675), slice 2 (676), slice 3 (677) and follow-ups (4b94092).
- Slice 4 in review, `v3/core` **53a21ab** (handoff.md): roles independent of the catalog copy (e7d0781); stacks:
  `serve/stop/status --stack`, GET /stacks, stack jobs, `stacks/reference.yaml` + `stacks/policy-perception.yaml`
  in the wheel (2b583a4, lead's OK 19:48Z); the reference app on `stacks/reference.yaml` through `tt-model deploy`
  with GR00T only `--with-optional` and the reference-app/licence wording (3d15f80); v1 deploy scripts removed and
  LIFECYCLE.md (9f859a2); one note per blocked optional group (988f95c).
- ui's asks (lead 20:01Z), in the same review: status rows carry `bundle` (cdbfa89; default for older callers in
  53a21ab). GET /stacks is ui's shape plus four instance keys (`state`, `container`, `why`, `started_by_stack`).
  Live, read-only (`bundle-human.txt`, 20:26Z): speech members show `jashansinghTT/cohost-speech-blackhole`, vision
  members `tacit/cohost-vision` (tt's name for the local package), and both stacks have ui's keys. CONTRACT 1, 3
  and 4 updated in ~/tacit (uncommitted).
- main merged (train slice 1, c0d0eaa) at 48cc94c. Two of policy's tests then failed: they build RunningModel
  without `bundle`. Fixed in running.py, not in their test.
- Suites on 53a21ab: backend 453 passed / 2 skipped, contract 92 (`suites-53a21ab.txt`).
- Human passes, nothing stopped or started (D29): `674-human.txt` (20:08Z: status --stack JSON; serve --stack
  reference reused all, exit 0; policy-perception refused by name: chip 3 held by GR00T N1.5); `679-noncold.txt`
  (20:05Z: demo up reused the three groups and started a scratch app; second up "already running", started [];
  down stopped only the app). Evidence: `evidence/core/674-679-human.md`.
- Policy's capped load run (19:48:18-19:49:37Z) watched: the vision co-host stayed healthy
  (`vision-watch-policy-load.txt`, 196 samples, no failure). CONTRACT 4 updated in ~/tacit.

- Train's take-chips questions (20:29Z) answered: `evidence/core/answer-train-take-chips.md`. Restore with
  `serve --stack reference` (by name; it waits for tt-model's ready lines and then probes every endpoint). Stop with
  `tt model stop <row.target>`, once per container.

## Next

1. After review: the cold `demo down`/`up` cycle once through tt when the lead schedules it (D29): 679.1, 679.2,
   674.2/674.3 on chips, 674.5, 677.3. If a guard refuses, stop there and report its wording.
2. Then: anything left on 706 (code) and whatever the lead routes to core.

## Blockers

None.

## For the lead

- Proposed fix, waiting for the lead's yes (not started): the vision co-host's stop target and its restore read the
  manifest from `$TT_ROBOTICS_HOME/build` only (only `~/.tacit` has it), so from another home tt is handed
  `tacit/cohost-vision` and refuses it. The fix: also look in `~/.tt-robotics` and `~/.tacit`, matching the
  container's label. It can go on top of 53a21ab or into the next slice.
- Hard-coded `~/tt-robotics` paths and references to the removed scripts outside my scope: listed in handoff.md.
- Cold-cycle plan in handoff.md.

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
- tt-cohost's owner: a co-host can wedge under bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`).
