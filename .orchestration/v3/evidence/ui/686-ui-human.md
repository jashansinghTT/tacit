# 686.UI: the Datasets page on the real API, as a person uses it

When: 2026-12-10, 21:30:18-21:30:41 UTC. Where: main's backend at `ca88326` (data slice 1 merged) on :8740, from main's
venv with a scratch home (`/tmp/ui-main-home.Pf2S`), serving my web build of `v3/ui` (the Datasets page on data's
shapes, `55647d2` + `c7e1148` + `2e34ed9`). Headless Chromium 1440×1000, `686-ui-human.mjs` and `686-ui-human-copy.mjs`.
Data's fixture datasets and main's policy recordings were copied to `/tmp/ui-686/` first, so nothing was written into
a checkout. Read-only toward the box: validating against the served X-VLA (chip 3, re-served by the lead at about
21:26) reads its `/info` only; no chip touched; nothing on chips 0-2 (core's cold cycle, D30).

| When (UTC) | What I did, what the page showed | Screenshot |
|---|---|---|
| 21:30:18 | `/datasets`: the policies status lists (X-VLA, chosen because it answers) and "A spec on disk" | |
| 21:30:18-20 | `lerobot-v3-xvla` against X-VLA: `tt robotics dataset validate /tmp/ui-686/lerobot-v3-xvla --model xvla-base-p150`; "Fits xvla-base-p150", reduced contract, what X-VLA takes; the dataset (LeRobot v3.0: 1 episode, 8 frames, 30 fps; 3 cameras 64x64, state 8, action 20, task "push the T"); six fields, each with the stream paired to it and how ("by name", "the only one" for the single action stream) | `686-ui-real-validate-fits-light.png` |
| 21:30:21 | `ros2-mismatch.mcap` against X-VLA: the job fails with data's card "6 fields of the dataset do not fit xvla-base-p150"; "What is wrong" lists each: the three missing cameras (the bag has `/camera/color/image_raw`), state width 8 vs 9, no instruction, action width 20 vs 7. No report table pretends otherwise | `686-ui-real-validate-mismatch-light.png` |
| 21:30:21-23 | Convert `ros2-droid` to LeRobot v3.0: `tt robotics dataset convert /tmp/ui-686/ros2-droid /tmp/ui-686/ros2-droid-lerobot --to lerobot`; "Wrote 1 episode (16 frames) to /tmp/ui-686/ros2-droid-lerobot: LeRobot v3.0 …", each topic and its LeRobot key, the next command | `686-ui-real-convert-light.png` |
| 21:30:23 | "Validate the copy" put its path into the form above | |
| 21:30:24 | Convert again: refused at once, "/tmp/ui-686/ros2-droid-lerobot exists and is not empty. Name a new directory as dst." | |
| 21:30:24 | Fine-tuning (GET /finetune): "Not available on this box", data's reason, and per family (GR00T N1.x, X-VLA, RLDX-1) what a job would need and what to do meanwhile | `686-ui-real-finetune-light.png` |
| 21:30:38-41 | The copy against GR00T N1.7's recording on disk (`--spec /tmp/ui-686/specs/GR00T-N1.7-3B-p150`; GR00T does not start on this box): fits, light and dark | `686-ui-real-validate-copy-spec-{light,dark}.png` |

Console errors: none, except the browser's own line for the expected 409 of the second convert.

## Found by using it, fixed

- No policy ran during the first try (21:25: X-VLA stopped, chips 0-2 in core's cold cycle), and the page offered only
  running policies, so it could validate nothing. Data's API also takes `spec` (a recording, /info JSON, spec --json):
  "A spec on disk" is now a choice, the only one when no policy runs (`c7e1148`).
- The form said "No policy runs" while status was still loading: it now waits for status (`2e34ed9`).
- A dataset that does not fit fails its command, and core's runner keeps only the card (`result: {}`), so its
  ValidationReport (the per-field table) does not reach the page; the page lists the card's detail lines, where data
  names every field. For core: keeping a failed command's stdout document as the job's result would let the page show
  the full report for a mismatch too.

## Verdict

686.UI on the real API: PASS (validate against a served policy and against a spec on disk, field errors named, convert
with the streams' new names and validate the copy, a refusal that says what to do, fine-tuning "not available" with
why and the hardware a job would need).
