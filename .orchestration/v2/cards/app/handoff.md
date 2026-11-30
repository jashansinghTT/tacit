# Handoff: app, tacit run, robot grammar, slice 7 (degraded mode fast)

Slice 6 is already on main (4d2b4cf); this review is the 5 commits after it.

Branch `v2/app` at `1d2412f` on main `2f14349` (robot M1 merged in; API.md conflict resolved by keeping both v2 sections).

```
1d2412f Leave the task-init hint out of tacit run
c431dda Skip a model that refused a connection instead of retrying every frame
202a9d7 Add tacit run: from a video to an evaluated policy in one command
87ad4ed Render the robot verbs' real flags in step previews
907cd5f Check the robot verbs in the grammar test for real
```

## What it gives
- **Slice 6 (CONTRACT 2b), already merged as 4d2b4cf:** expert and trainee as free-text names (person rows `x_<slug>`; `expert` stays `{id, name, title}`,
  PATCH takes a name); consent `{motion_data, video, by, at}` + v1 keys mirrored, none until given;
  `tacit.people.require_consent(skill)` → 409 `consent_required` (for robot's human-motion exports); lesson `trainee`;
  `/api/box` `host_load`, `devices` (sysfs/hwmon only), per chip `served_by`, `serve_command`, `recipe_group`, `optional`.
  CLI `skill ingest --expert/--consent`, `skill consent <skill> [--by] [--revoke]`.
- **Robot verbs checked for real** in tests/contract/test_grammar.py (xfail dropped); **GRAMMAR** names the robot CLI's
  real flags (task check --episodes; dataset build --workers/--seed/--source; train --policy/--device/--batch/--lr/...;
  eval --workers/--preset), so previews render them instead of listing them as unrendered.
- **`tacit run <video|skill> [--preset realistic|quick] [--title/--expert/--consent]`**: skill → task check → dataset →
  train → eval vs scripted, each stage's own command printed, its job followed; stops with a card when the scripted
  expert fails the task check. CONTRACT 4's NOT_YET is now empty.
- **Slice 7:** a model that refused a connection is skipped for 15 s (`TACIT_MODEL_DOWN_S`) instead of retried every
  frame; busy (read timeout) or erroring models are not skipped; a success or healthy check clears it.

## Gate evidence
- backend **170 passed, 1 skipped**; tests/contract **46 passed**; sim **106 passed, 6 skipped** (worktree .venv).
- Real `tacit run sk_440d1459 --preset quick` (CPU only, no model calls): every stage, test-id 50/50 (95% CI 92.9-100.0)
  paired with scripted; evidence/app/run-and-degraded.md.
- Degraded: the 38.2 s clip with every model unreachable processes in **22 s** (perceive 12.0 s), v1 took 238 s; the
  unit test shows 40 frames → 1 call per vision model (40 with the breaker off).
- Slice 6 live: evidence/app/slice6-box-people.md.

## Notes
- The tt-smi I left stuck at 18:26 is gone (18:38).
- CONTRACT 2b wording: `expert` stays an object; PATCH takes a string.
- After merge: re-run deploy/release.sh --force (I can do it when resumed) so cli's pin carries run, setup verbs and slice 6.
