# v2/app backend against the real model stack (read-only)

2026-11-30T17:42:39Z. `tacit serve` from the v2/app worktree (37480f2), port 18711, scratch TACIT_HOME. Models served by the cli card through tt (evidence/cli/bringup.md); this app only called them. Nothing was served or stopped.

## GET /api/box (totals and chips)
```
totals {'models': 9, 'healthy': 8, 'chips': 4}
 chip 0 tacit-vision ok [('hamer', True), ('gaze', True), ('rfdetr', True), ('vggt', True)]
 chip 1 cohost-speech ok [('whisper', True), ('tts', True), ('music', True)]
 chip 2 gpt-oss-20b-fast ok [('llm', True)]
 chip 3 gr00t down [('gr00t', False)]
```

## GET /api/pipeline
```
  setup  done | MediaPipe models present · 0 sample videos | tt tacit setup
  serve vision done | 4 of 4 answering | tt serve /home/jashan/.cache/tacit-v2-app/live2/home/build/cohost-vision/tt_kernel_manifest.json --device-id 0 --port 21000 --profile p150 --detach
  serve speech done | 3 of 3 answering | tt serve jashansinghTT/cohost-speech-blackhole --device-id 1 --port 21010 --profile p150 --detach
  serve llm done | 1 of 1 answering | tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach
  serve gr00t idle | Not serving | tt serve changh95/GR00T-N1.7-3B-p150 --device-id 3 --port 21030 --detach
```
The rendered serve commands equal the cli card's bring-up commands except its `-y`; the vision manifest path is this app's TACIT_HOME. Live container names (docker ps) equal the recipe's derived names: tt-model-cohost-vision-p150, tt-model-cohost-speech-blackhole-p150, tt-model-gpt-oss-20b-blackhole-fast-p150, tt-model-gr00t-n1.7-3b-p150-default. GR00T's container is up but not answering, so its step shows idle; slice 3's board states will show it as booting.

## Processing a clip on the real models (web/public/mock/samples/sort.mp4, 38.2 s): job_7e097eae
```
status done | cli tt tacit skill process sk_7b738592 | started 2026-11-30T17:40:41Z finished 2026-11-30T17:42:23Z
   done     Decode the video              3252 ms | 1280x720, 38.2 s
   done     Hands, gaze and parts        29643 ms | 382 frames
   done     Find the steps                  45 ms | 6 steps; objects: clock
   done     Write steps, why and SOP     16360 ms | "Hand Positioning on Bench"
   done     3D check                      3443 ms | score 0.92: verified
   done     3D twin                        108 ms | 382 frames, 60000 points
   done     Narration                    49382 ms | 3 of 7 lines now, the rest in the background
   done     Ready                            6 ms | 6 steps, verification verified
```

### Log (GET /api/jobs/{id}/log)
```
  1 info  ▸ Decode the video: transcode for the browser, sample at 10 fps
  2 info  ✓ Decode the video 3.3s: 1280x720, 38.2 s
  3 info  ▸ Hands, gaze and parts (MediaPipe@cpu, HaMeR@0, Gaze-LLE@0, RF-DETR@0)
  4 info    10 / 382 frames
  5 info    40 / 382 frames
  6 info    70 / 382 frames
  7 info    100 / 382 frames
  8 info    130 / 382 frames
  9 info    160 / 382 frames
 10 info    190 / 382 frames
 11 info    220 / 382 frames
 12 info    250 / 382 frames
 13 info    280 / 382 frames
 14 info    310 / 382 frames
 15 info    340 / 382 frames
 16 info    370 / 382 frames
 17 info  ✓ Hands, gaze and parts 29.6s: 382 frames
 18 info  ▸ Find the steps: carried objects, hand activity and gaze
 19 info  ✓ Find the steps 0.0s: 6 steps; objects: clock
 20 info  ▸ Write steps, why and SOP (gpt-oss-20b@2)
 21 info    steps, why notes and robot program written
 22 info  ✓ Write steps, why and SOP 16.4s: "Hand Positioning on Bench"
 23 info  ▸ 3D check (VGGT-1B@0)
 24 info  ✓ 3D check 3.4s: score 0.92: verified
 25 info  ▸ 3D twin: body, hands, gaze and parts in the rebuilt scene
 26 info  ✓ 3D twin 0.1s: 382 frames, 60000 points
 27 info  ▸ Narration (S2 Pro@1)
 28 info    1 / 7 lines
 29 info    2 / 7 lines
 30 info    3 / 7 lines
 31 info  ✓ Narration 49.4s: 3 of 7 lines now, the rest in the background
 32 info  ▸ Ready
 33 info  ✓ Ready 0.0s: 6 steps, verification verified
 34 info  Done
```

### GET /api/skills/sk_7b738592/pipeline (skill step)
```
skill done | 6 steps · 3D check verified | tt tacit skill process sk_7b738592 | job job_7e097eae | logs: tt tacit logs job_7e097eae --follow
skill: ready | Hand Positioning on Bench | 6 steps | verification verified 0.923
```
