# qa after core's cold cycle and train's window (21:40-21:45 UTC)

A fresh `bash -l`, `source env.sh`, the team's tt (TT-Robotics main ca88326, `2.0.0b2 (2c3f153)`). Read-only on chips
0-3 (owners: core 0-2, lead 3) except one ordinary TTS request to S2 Pro (677.4). Raw: `raw/qa-cold-confirm.txt`,
`raw/qa-full-fwd.txt`, `raw/qa-677.4.txt`, `raw/qa-680.2.txt`; records `runs/20261210T2140*`, `runs/20261210T2142*`.

## The cold rows, confirmed read-only as a new user (core ran the stops and starts, `evidence/core/cold-cycle.md`)

| Row | What a new user sees now (21:40:45 UTC) | qa |
|---|---|---|
| 674.2 / 676.2 | `TT_ROBOTICS_HOME=…/demo-home tt robotics status --stack reference`: hamer, gaze, rfdetr, vggt (chip 0, 21000-21003), whisper, s2pro, music3 (chip 1, 21010-21012), llm (chip 2, 21020/v1), all `ready`; containers `tt-model-cohost-vision-p150.vision`, `…speech`, `…llm` (tt-model deploy's names) | end state consistent with core's PASS; the cold run itself is core's evidence, re-run by qa in the agreed window with 679.4 |
| 674.3, 674.5, 677.3 | not observable read-only (a rollback, stops) | core's evidence; qa's cold pass later |
| 679.1 | `demo status` in the demo home: app running at http://127.0.0.1:8711, chips 0-2 ready, licences line; `/api/health` answers with home = the demo home | end state consistent; F6 nit: "degraded: an optional group is not ready" while chip 3 serves X-VLA on purpose |
| 679.2 | not observable without `demo down` | core's evidence; qa's cold pass later |
| holders | `/proc/driver/tenstorrent/N/pids`: each chip one model process plus `tt_telemetry_server` (the root watcher, D32) | consistent with `status` |

## Suites and load rows

- tests/e2e/v3 through `tt robotics` itself, API on qa's :8760 (main ca88326): **45 passed**, 3 opt-in skipped,
  21:40:57-21:41:47 UTC (`runs/20261210T214057Z-v3/`).
- **677.4 PASS** (`QA_LOAD=1`): one TTS request to S2 Pro (200 in 16.2 s); `status` read S2 Pro `busy — running a
  request on the chip` from 21:42:03 to 21:42:16, then `ready — answers` at 21:42:19; Whisper in the same co-host
  `ready` throughout.
- **680.2 PASS** on the CPU through `tt robotics` (`QA_LOAD=1`, scratch home): tt_rsl_rl 69b06dc fetched and set up
  (torch 2.11 CPU, rsl_rl) in seconds, `train cartpole --backend cpu --iterations 5`: 5/5 iterations, reward 50.2, 7.0 s,
  checkpoint `model_4.pt`, `where` = "the CPU (upstream rsl_rl PPO, 8 threads)"; `sim --checkpoint RUN --episodes 4
  --no-video`: mean return 372, the task check "the pole stays up for the whole 500-step episode" passed 1 of 4,
  reported as such (honest scope, v3 D10). The chip run is train's evidence.
