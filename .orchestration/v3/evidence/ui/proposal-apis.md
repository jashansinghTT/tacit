# ui's proposals for endpoints the UI reads (for the lead to pass on; the owner decides)

Written by ui, 2026-12-10. Each is what `web/` reads today on its mock (`web/src/lib/{datasets,train}.ts`), so an
owner that keeps these shapes needs no UI change; an owner that changes them tells ui through the lead.

## For data (DEVSTACK-686; CONTRACT 3 has the routes but no shapes)

`POST /api/robotics/dataset/validate` `{path, model, format?}` → `{job, command}`; the job runs
`tt robotics dataset validate PATH --model NAME [--format lerobot|rosbag2] --json` (exit 0 iff `ok`; exit 1 still prints
the report, which the job's `result` carries). Refused before a job as `GET /spec` refuses (404 `no_policy`, 503
`starting`, …) and 400 without a path. Result `ValidationReport`:

```jsonc
{"ok": false, "path": "~/datasets/droid-bag", "format": "rosbag2",          // lerobot | rosbag2
 "model": "gr00t", "contract": "full",                                     // the running policy checked against
 "episodes": 12, "frames": 4320, "fps": 15,
 "mapping": [{"spec": "images.exterior_image_1_left", "dataset": "/camera/exterior/image_raw", "ok": true, "note": "1280×720"},
             {"spec": "state.eef_9d", "dataset": null, "ok": false, "note": null},
             {"spec": null, "dataset": "/imu", "ok": true, "used": false, "note": "6 values"}],   // recorded, not read
 "errors": [{"field": "state.eef_9d", "problem": "missing state group", "expected": "9 values", "got": "nothing"}],
 "notes": []}
```

`errors[]` uses policy's `{field, problem, expected, got}` and its field names (`images.<camera>`, `state.<group>`,
`actions.<group>`, `instruction`) and problems (`missing camera`, `wrong frame size`, `missing state group`, `wrong
state width`, `missing action group`, `wrong action width`, `missing instruction`).

`POST /api/robotics/dataset/convert` `{src, to, dst?}` → `{job, command}`; the job runs
`tt robotics dataset convert SRC --to lerobot|rosbag2 [--out DST] --json`. Result `ConvertResult`:
`{"ok": true, "src": "…", "dst": "…-lerobot", "from": "rosbag2", "to": "lerobot", "episodes": 12, "frames": 4320, "notes": []}`.

Fine-tuning: the page says "not available" in one line and calls nothing; a `finetune` endpoint can come later.

## For train (DEVSTACK-680, 685)

- A URL for a playback's video. `SimResult.video` is a path on the box; a browser cannot open it. The Train page
  shows the path today. Proposal: `GET /api/robotics/sim/{id}/video` (or the result gives `video_url`).
- `GET /api/robotics/train/runs/{id}/metrics` → `{"rows": [{"iteration", "wall_s", "reward", "episode_length"}]}`,
  the rows of the run's `metrics.csv` (`Train/mean_reward`, `Train/mean_episode_length`), for the reward chart; while a
  run runs, the rows so far. Without it the chart is left out (the runs table keeps the last reward).
- **Built** by train (f1b34a7, on main at c0d0eaa): `SimResult.video_url` = `/api/robotics/sim/{id}/video` next to
  `video` (the path); the metrics rows count iterations from 1 and `episode_length` may be null; POST /train and /sim
  answer `{job}` only. `web/` reads these shapes since `893b12b`.

## For core

- `GET /api/robotics/stacks` (shape in `ia.md`).
- Status rows: a co-host member's `model` is its model's name, so the catalog cannot tell that a co-host bundle
  (the speech co-host) runs; a `bundle` field on the row (the tt-model bundle id of its container) would let the
  catalog say "running" instead of offering Serve that core then refuses.
