# The app's CLI verbs on the real models

2026-11-30T18:05:31Z, v2/app at 0574b17. `tacit up --recipe no-gr00t.toml --port 18713` (scratch TACIT_HOME, the three running groups reused; no model served or stopped), then the verbs, then `tacit down` (stopped only the app).

## tacit skill ingest (sort.mp4, 38.2 s) — 2 min 43 s, exit 0
```
$ tacit skill ingest /tmp/app-sort-clip.mp4 --title "Sort parts on the bench"
Uploading app-sort-clip.mp4 (487.0 KB) to http://127.0.0.1:18713
Processing sk_440d1459
▸ Decode the video: transcode for the browser, sample at 10 fps
✓ Decode the video 1.7s: 1280x720, 38.2 s
▸ Hands, gaze and parts (MediaPipe@cpu, HaMeR@0, Gaze-LLE@0, RF-DETR@0)
  10 / 382 frames
  40 / 382 frames
  80 / 382 frames
  120 / 382 frames
  160 / 382 frames
  200 / 382 frames
  240 / 382 frames
  280 / 382 frames
  310 / 382 frames
  340 / 382 frames
  370 / 382 frames
✓ Hands, gaze and parts 23.6s: 382 frames
▸ Find the steps: carried objects, hand activity and gaze
✓ Find the steps 0.0s: 6 steps; objects: clock
▸ Write steps, why and SOP (gpt-oss-20b@2)
  steps, why notes and robot program written
✓ Write steps, why and SOP 18.9s: "Hand Positioning on Workbench"
▸ 3D check (VGGT-1B@0)
✓ 3D check 3.7s: score 0.92: verified
▸ 3D twin: body, hands, gaze and parts in the rebuilt scene
✓ 3D twin 0.3s: 382 frames, 60000 points
▸ Narration (S2 Pro@1)
  1 / 7 lines
  2 / 7 lines
  3 / 7 lines
✓ Narration 114.5s: 3 of 7 lines now, the rest in the background
▸ Ready
✓ Ready 0.0s: 6 steps, verification verified
Done
Skill sk_440d1459 is ready: http://127.0.0.1:18713/skills/sk_440d1459
   “Hand Positioning on Workbench” · 6 steps · 3D check verified · 0.92
Next: tacit task init sk_440d1459
```
This run showed the title bug fixed in the next commit: the writer replaced the given title. After the fix (title locked with PATCH):
```
$ tacit skill ingest /tmp/app-sort-clip.mp4 --title "Sort parts on the bench" --detach
Uploading app-sort-clip.mp4 (487.0 KB) to http://127.0.0.1:18713
Processing sk_1d78eb83
Job job_0e6c6be9: tt tacit skill process sk_1d78eb83
→ Follow it: tacit logs job_0e6c6be9 --follow
$ tacit cancel <job>; tacit skill show <skill>
sk_1d78eb83  Sort parts on the bench  (draft)
```

## jobs, logs, skill show, open, status
```
$ tacit jobs --limit 3
JOB           KIND     STATUS  DONE  SKILL        COMMAND
job_b9a00b0b  process  done    100%  sk_440d1459  tt tacit skill process sk_440d1459
$ tacit logs job_b9a00b0b --after 30
✓ Ready 0.0s: 6 steps, verification verified
Done
$ tacit open
http://127.0.0.1:18713
   From another machine: ssh -L 18713:127.0.0.1:18713 <this box>, then open http://127.0.0.1:18713
```

## Tests
```
backend/tests: 113 passed (test_cli_verbs 8: lookup order, absent app card, ingest+follow+list+show+jobs+logs+cancel, refusals, TACIT_FAULT card, --detach, lesson/audit/open, unknown job)
tests/contract: 30 passed; sim: 37 passed, 2 skipped
```
