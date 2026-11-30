# Slice 2 evidence: jobs, logs, commands, pipeline (live)

`tacit serve` from the v2/app worktree at afc8243, port 18711, scratch TACIT_HOME, no model servers (degraded mode), 2026-11-30T17:16:46Z.

## Upload and process
```
POST /api/skills (multipart web/public/mock/samples/fake.mp4) -> skill sk_40975c6f
POST /api/skills/sk_40975c6f/process
{"job_id":"job_902f18a0","command":"tt tacit skill process sk_40975c6f"}
```

## Cancel the running job
```
POST /api/jobs/job_902f18a0/cancel
{'status': 'cancelling', 'stage': 'perceive', 'cli': 'tt tacit skill process sk_40975c6f'}
GET /api/jobs/job_902f18a0 -> status cancelled
stages: [('decode', 'done'), ('perceive', 'cancelled'), ('steps', 'pending'), ('write', 'pending'), ('verify', 'pending'), ('twin', 'pending'), ('narrate', 'pending'), ('ready', 'pending')]
started_at 2026-11-30T17:15:25Z finished_at 2026-11-30T17:16:46Z
POST /api/jobs/job_902f18a0/cancel again -> 409 not_running
```

## Log, paged
```
GET /api/jobs/job_902f18a0/log?after=0&limit=6
  {"n": 1, "t": 1796058925.554, "level": "info", "text": "▸ Decode the video: transcode for the browser, sample at 10 fps"}
  {"n": 2, "t": 1796058931.877, "level": "info", "text": "✓ Decode the video 6.3s: 1280x720, 12.0 s"}
  {"n": 3, "t": 1796058931.885, "level": "info", "text": "▸ Hands, gaze and parts (MediaPipe@cpu, HaMeR@0, Gaze-LLE@0, RF-DETR@0)"}
  {"n": 4, "t": 1796058939.684, "level": "info", "text": "  10 / 120 frames"}
  {"n": 5, "t": 1796058947.143, "level": "info", "text": "  20 / 120 frames"}
  {"n": 6, "t": 1796058953.985, "level": "info", "text": "  30 / 120 frames"}
  next: 6
GET /api/jobs/job_902f18a0/log?after=<last-3> (the tail)
  {"n": 13, "t": 1796059003.719, "level": "info", "text": "  100 / 120 frames"}
  {"n": 14, "t": 1796059006.516, "level": "warn", "text": "Cancelling…"}
  {"n": 15, "t": 1796059006.716, "level": "warn", "text": "Cancelled"}
```

## WS /ws/jobs/{id} (a client that connected right after the job started)
```
messages: 41 {'snapshot': 15, 'log': 14, 'step': 2, 'progress': 10}
   {"type": "step", "key": "decode", "state": "done", "label": "Decode the video", "detail": "1280x720, 12.0 s"}
   {"type": "step", "key": "perceive", "state": "start", "label": "Hands, gaze and parts", "detail": ""}
   first log event: {"type": "log", "n": 2, "t": 1796058931.877, "level": "info", "text": "✓ Decode the video 6.3s: 1280x720, 12.0 s"}
   last message: snapshot status cancelled
```

## GET /api/jobs?skill_id=…
```
  job_902f18a0 process cancelled tt tacit skill process sk_40975c6f False
```

## GET /api/pipeline
```
  setup  done | MediaPipe models present · 0 sample videos | tt tacit setup
  serve vision idle | Not serving | tt serve /home/jashan/.cache/tacit-v2-app/live/home/build/cohost-vision/tt_kernel_manifest.json --device-id 0 --port 21000 --profile p150 --detach
  serve speech idle | Not serving | tt serve jashansinghTT/cohost-speech-blackhole --device-id 1 --port 21010 --profile p150 --detach
  serve llm idle | Not serving | tt serve jashansinghTT/gpt-oss-20b-blackhole-fast --device-id 2 --port 21020 --profile p150 --detach
  serve gr00t idle | Not serving | tt serve changh95/GR00T-N1.7-3B-p150 --device-id 3 --port 21030 --detach
```

## GET /api/skills/sk_40975c6f/pipeline
```
  skill cancelled chips:0-2 | Not processed yet | tt tacit skill process sk_40975c6f | run: {'method': 'POST', 'path': '/api/skills/sk_40975c6f/process', 'params': {}}
  task idle cpu | Not available in this build yet | tt tacit task check sk_40975c6f | run: None
  dataset idle cpu | Not available in this build yet | tt tacit dataset build sk_40975c6f --preset realistic | run: None
  train idle cpu | Not available in this build yet | None | run: None
  eval idle cpu | Not available in this build yet | None | run: None
  export idle cpu | Not available in this build yet | None | run: None
  deploy idle cpu | Not available in this build yet | None | run: None
```
