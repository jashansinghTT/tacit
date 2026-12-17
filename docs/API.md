# TT-Robotics backend API (v1 contract)

Base: `http://127.0.0.1:8710`. JSON unless noted. Times are seconds (floats) unless the field
ends in `_ms`. Image and audio payloads over WebSockets are base64 strings. Media files are served
under `/media/...` (URLs in responses are absolute paths on the same origin).

Every response that used a model includes `served_by`: a list of
`{model, chip, backend: "tt"|"cpu"|"cache"|"mock", ms}` so the UI can badge non-TT results.

The web client sends `X-TT-Robotics-User: <user_id>` (demo persona); `X-Tacit-User`, its name before 2026-12-04, is still read. Seeded users:
`u_maria` (expert), `u_sam` (trainee), `u_priya` (manager), `u_atlas` (buyer).

## System

### `GET /api/health`
`{"ok": true, "version": "0.1.0"}`

### `GET /api/box`
```json
{"host": "tt-blackhole-01", "updated_at": "2026-10-27T18:40:00Z",
 "chips": [
  {"id": 0, "board": "p300c", "group": "tt-robotics-vision", "status": "ok",
   "models": [
     {"name": "HaMeR", "role": "3D hands", "port": 21000, "healthy": true, "p50_ms": 4.9, "calls": 1204, "backend": "tt"},
     {"name": "Gaze-LLE", "role": "gaze", "port": 21001, "healthy": true, "p50_ms": 7.1, "calls": 1204, "backend": "tt"}],
   "memory": {"dram_gib": 9.8, "dram_total_gib": 32.0}}],
 "totals": {"models": 9, "healthy": 9, "chips": 4}}
```

### `GET /api/users` → `[{"id": "u_maria", "name": "Maria Chen", "role": "expert", "title": "Senior assembler", "avatar": "/media/avatars/maria.png"}]`

### `GET /api/samples`
`[{"id": "smp_sort", "title": "Sorting parts into a kit", "video": "/media/samples/sort.mp4", "thumb": "/media/samples/sort.jpg", "duration": 38.2, "kind": "real"}, {"id": "smp_fake", "kind": "ai-generated", ...}]`

## Skills

### `POST /api/skills`
Body (JSON) one of: `{"source": "sample", "sample_id": "smp_sort"}`, `{"source": "live"}`.
Or multipart with `file` (video) and optional `title`.
→ `{"skill_id": "sk_ab12cd", "status": "draft"}`

### `GET /api/skills?status=ready&expert_id=u_maria` → `[SkillSummary]`
`SkillSummary`: `{id, title, summary, status, created_at, expert {id, name}, thumb, duration, steps_count, verification_status, listed}`

### `GET /api/skills/{id}` → `Skill`
```json
{"id": "sk_ab12cd", "title": "Sort fasteners into the kit tray", "summary": "...",
 "status": "draft|processing|ready|failed", "created_at": "...",
 "expert": {"id": "u_maria", "name": "Maria Chen", "title": "Senior assembler"},
 "source": {"kind": "live|upload|sample", "video": "/media/skills/sk_ab12cd/source.mp4", "fps": 30, "duration": 38.2, "width": 1280, "height": 720},
 "consent": {"motion": true, "gaze": true, "voice_text": true, "raw_video": false, "signed_by": "u_maria", "signed_at": "..."},
 "steps": [{"id": "st1", "index": 1, "t_start": 0.0, "t_end": 6.2, "title": "Pick up the bracket",
            "instruction": "Take the bracket from the left bin with your right hand.",
            "why": "The left bin holds the pre-drilled ones, so they line up with the jig.",
            "why_source": "expert|inferred", "keyframe": "/media/skills/sk_ab12cd/kf_01.jpg",
            "objects": ["bracket"], "hand": "right", "gaze_target": "left bin", "tips": ["..."]}],
 "qa": [{"step_id": "st1", "t": 5.1, "question": "Why that bin first?", "question_audio": "/media/...wav", "answer": "...", "answer_audio": "/media/...wav"}],
 "sop_markdown": "# Sort fasteners\n...",
 "quiz": [{"q": "...", "choices": ["...", "..."], "answer": 1, "explain": "..."}],
 "safety": ["Check the gauge before opening the valve."],
 "verification": {"status": "pending|verified|suspect", "score": 0.93, "method": "VGGT multi-view consistency",
                  "details": {"views": 4, "reproj_px": 1.8, "depth_stability": 0.95}, "checked_at": "...",
                  "pointcloud": "/api/skills/sk_ab12cd/pointcloud"},
 "robot": {"program": [{"op": "pick", "object": "bracket"}, {"op": "place", "target": "left bin"}],
           "policy": {"status": "untrained|training|trained|failed", "success_rate": 0.95, "trials": 20, "trained_at": "..."},
           "gr00t": {"last_run": "..."}},
 "listing_id": null,
 "models_used": [{"model": "HaMeR", "chip": 0, "calls": 380, "p50_ms": 4.8, "backend": "tt"}]}
```

### `PATCH /api/skills/{id}` with any of `title`, `summary`, `steps` (edited text), `qa` answers → `Skill`
### `DELETE /api/skills/{id}` → `{"ok": true}`

### `GET /api/skills/{id}/tracks` → `Tracks`
```json
{"fps": 10, "width": 1280, "height": 720,
 "frames": [{"t": 0.0,
   "hands": [{"side": "right", "bbox": [x1, y1, x2, y2], "lm2d": [[x, y] × 21], "world": [[x, y, z] × 21],
              "cam_t": [x, y, z], "score": 0.97, "source": "hamer+mediapipe"}],
   "pose": {"lm2d": [[x, y, vis] × 33], "world": [[x, y, z] × 33]},
   "head": {"bbox": [x1, y1, x2, y2]},
   "gaze": {"x": 640.0, "y": 410.0, "inout": 0.91, "target": "left bin"},
   "objects": [{"label": "cup", "score": 0.92, "box": [x1, y1, x2, y2]}]}]}
```
Pixel coordinates are in source-video pixels. `world` landmarks are metres (MediaPipe world
coordinates for the hand, origin at the hand's centre); `cam_t` is HaMeR's hand translation in
camera space (metres, camera looking down +z).

### `GET /api/skills/{id}/twin` → `Twin`
```json
{"fps": 10, "frames": [{"t": 0.0, "body": [[x, y, z] × 33], "hands": {"left": [[x, y, z] × 21] | null, "right": [...]},
  "gaze": {"origin": [x, y, z], "target": [x, y, z]} | null, "objects": [{"label": "cup", "pos": [x, y, z]}]}],
 "bounds": {"min": [x, y, z], "max": [x, y, z]}, "up": [0, 1, 0]}
```
3D frame: metres, y up, the table near y = 0, the expert facing -z.

### `GET /api/skills/{id}/pointcloud` → binary `application/octet-stream`
Little-endian float32 `[x, y, z, r, g, b] × N` (rgb in 0..1), N ≤ 60000. Header `X-Points: N`.

### `POST /api/skills/{id}/process` → `{"job_id": "job_9f..."}` (runs F2)
### `POST /api/skills/{id}/verify` → `{"job_id": "..."}` (runs F3 alone)

## Jobs

### `GET /api/jobs/{id}`
```json
{"id": "job_9f", "kind": "process|verify|train|evaluate", "skill_id": "sk_ab12cd",
 "status": "queued|running|done|failed", "progress": 0.42, "stage": "perceive",
 "stages": [{"name": "decode", "status": "done", "ms": 812, "detail": "380 frames at 10 fps"},
            {"name": "perceive", "status": "running", "progress": 0.6, "models": ["HaMeR@0", "Gaze-LLE@0", "RF-DETR@0", "MediaPipe@cpu"]}],
 "error": null, "result": {}}
```
### `WS /ws/jobs/{id}` → the same object, pushed on every change, then closed when done or failed.

## Live capture

### `WS /ws/capture/{skill_id}`
Client → server:
- `{"type": "frame", "t": 1.23, "jpeg": "<b64>"}` about 10 per second, 960×540 or smaller.
- `{"type": "answer", "t": 12.0, "wav": "<b64 16 kHz mono wav>"}`: one spoken answer (cut by VAD in the browser).
- `{"type": "say", "text": "..."}`: typed answer instead of voice.
- `{"type": "stop"}`.

Server → client:
- `{"type": "analysis", "t": 1.23, "hands": [...], "pose": {...}, "head": {...}, "gaze": {...}, "objects": [...], "timing_ms": {"mediapipe": 9.1, "hamer": 5.0, "gaze": 7.2, "rfdetr": 4.4, "total": 31.0}, "served_by": [...]}` (same shapes as Tracks frames).
- `{"type": "event", "t": 4.9, "kind": "grasp|release|move|look|pause", "hand": "right", "object": "bracket"}`
- `{"type": "step", "step": {...partial step...}}` when a step boundary closes.
- `{"type": "coach", "id": "q3", "t": 5.1, "text": "Why did you take the bracket from the left bin?", "audio": "/media/...wav" | null, "pending_audio": true|false}`: the text arrives first; when `pending_audio` is true the voice follows as
  `{"type": "coach_audio", "id": "q3", "audio": "/media/tts/....wav", "duration": 1.8}` (S2 Pro takes ~2x real time).
- Answers may also be sent with `"question_id": "q3"` to attach them to a specific question.
- `{"type": "transcript", "question_id": "q3", "text": "Because the left ones are pre-drilled.", "ms": 410}`
- `{"type": "saved", "skill_id": "sk_ab12cd", "job_id": "job_..."}` after `stop` (processing starts).
- `{"type": "error", "message": "..."}`

## Speech

### `POST /api/speech/tts` `{"text": "...", "voice": "default", "lang": "en"}` → `{"audio": "/media/tts/<hash>.wav", "duration": 2.3, "served_by": [...]}` (cached by text hash)
### `POST /api/speech/stt` multipart `file` (wav/webm) → `{"text": "...", "served_by": [...]}`
### `POST /api/skills/{id}/answer` multipart `file` (voice) or `text`, plus `step_index` or `question` → `{"text", "skill"}`: the expert answers a pending why-question after capture; the step's `why` becomes theirs.

## Learn (training use case)

### `GET /api/learn/lessons` → `[{skill_id, title, steps_count, duration, expert, thumb, progress}]` for the current user
### `GET /api/learn/lessons/{skill_id}` → `{skill_id, title, steps: [{index, title, instruction, why, keyframe, t_start, t_end, narration_audio}], quiz, intro_audio}`
### `POST /api/learn/sessions` `{"skill_id": "...", "lang": "en"}` → `{"session_id": "ls_..."}`
### `WS /ws/learn/{session_id}`
Client: `{"type": "frame", "t": .., "jpeg": ".."}`, `{"type": "step", "index": 2}`, `{"type": "stop"}`.
Server: `{"type": "analysis", ...}` (hands only), `{"type": "feedback", "step_index": 2, "score": 0.78, "phase": 0.55, "hint": "Turn your wrist a quarter turn before you place it.", "done": false}`, `{"type": "step_done", "step_index": 2, "score": 0.86}`.
### `POST /api/learn/sessions/{id}/complete` `{"quiz_answers": [1, 0, 2]}` → `{"score": 0.9, "passed": true, "certificate": "/media/certs/....png"}`
### `GET /api/learn/progress` (manager) → `[{"trainee": {...}, "skill_id": "...", "steps_done": 4, "steps_total": 5, "best_score": 0.86, "passed": true, "updated_at": "..."}]`

### `POST /api/tutor/{skill_id}/ask` `{"question": "...", "lang": "en"}` or multipart `audio`
→ `text/event-stream`: `event: transcript` `{"text"}` (if audio was sent), `event: delta` `{"text": ".."}` × n,
`event: audio` `{"index": 0, "audio": "/media/tts/...wav", "duration": 2.1}` × n (one per sentence, in order; play them
back to back as they arrive), `event: done` `{"text": "...", "audio_parts": 2, "sources": ["st2"], "question": "..."}` as soon as the text is final (audio events for the remaining sentences may follow it), then `event: end` closes the stream.
Multipart form fields: `audio` (wav/webm), `question`, `lang`, `history` (JSON list of `{role, content}`).

## Robot Lab

### `GET /api/robot/scene` → `{"bodies": [{"name": "table", "mesh": "/sim/table.glb", ...}], "robot": {"urdf_glb": "/sim/panda.glb", "joints": [...]}, "objects": [...], "targets": [...], "cameras": {...}}`
### `GET /api/robot/{skill_id}` → `{"program": [...], "policy": {...}, "runs": [{"id", "mode", "success", "at"}]}`
### `POST /api/robot/{skill_id}/train` `{"demos": 200, "epochs": 30}` → `{"job_id"}` (job result: `{"loss_curve": [[epoch, loss]], "policy_path": "..."}`)
### `POST /api/robot/{skill_id}/evaluate` `{"trials": 20, "seed": 0}` → `{"job_id"}` (job result: `{"success_rate": 0.95, "trials": [{"seed": 0, "success": true, "steps": 412, "reason": null}]}`)
### `POST /api/robot/{skill_id}/run` `{"mode": "replay|policy|gr00t|scripted", "seed": 3, "realtime": true}` → `{"run_id": "rr_..."}`
### `WS /ws/robot/{run_id}`
Server: `{"type": "meta", "joints": ["panda_joint1", ...], "objects": ["bracket", ...], "dt": 0.0333}` then
`{"type": "state", "t": 1.2, "qpos": [9 floats: 7 arm + 2 fingers], "objects": [{"name": "bracket", "pos": [x, y, z], "quat": [w, x, y, z]}], "ee": [x, y, z], "gripper": 0.04, "phase": "pick bracket"}` at 30 Hz,
`{"type": "camera", "name": "exterior|wrist", "jpeg": ".."}` at 5 Hz (only in gr00t mode), `{"type": "gr00t", "ms": 66.1, "instruction": "..."}`,
`{"type": "done", "success": true, "reason": null}`.
The sim frame is MuJoCo's: metres, z up. The web viewer converts to three.js y-up.

## Skill Exchange (selling use case)

### `GET /api/exchange/listings?q=&industry=&robot=&verified=true` → `[Listing]`
`Listing`: `{id, skill_id, title, summary, thumb, preview_video, expert {id, name}, plant, industry, robot_types: ["franka", "ur5"], verified, consent, price: {training: 49, robot_deploy: 499, exclusive: 9900}, currency: "USD", royalty_split: {expert: 0.7, plant: 0.3}, licenses_sold, rating, created_at, demo: false}`
### `GET /api/exchange/listings/{id}` → `Listing` plus `{"skill": Skill (no raw video), "contents": {"episodes": 200, "hours_of_motion": 0.4, "formats": ["tt-robotics-json", "lerobot"]}, "terms": "..."}`
### `POST /api/exchange/listings` `{"skill_id", "price": {...}, "royalty_split": {...}, "industry", "robot_types", "consent": {...}}` → `Listing`
### `POST /api/exchange/listings/{id}/license` `{"license_type": "training|robot_deploy|exclusive"}` (buyer from `X-TT-Robotics-User`) → `{"license_id": "lic_...", "receipt": {"amount": 499, "currency": "USD", "royalties": [{"to": "u_maria", "amount": 349.3}, {"to": "plant", "amount": 149.7}]}, "download": "/api/exchange/licenses/lic_.../pack.zip"}`
### `GET /api/exchange/library` (buyer) → `[{"license": {...}, "listing": {...}}]`
### `GET /api/exchange/licenses/{id}/pack.zip` → `application/zip`
### `GET /api/earnings` (expert) → `{"total": 1234.5, "currency": "USD", "by_month": [["2026-10", 349.3]], "entries": [{"at", "listing_id", "skill_title", "buyer", "license_type", "amount"}]}`

## Errors
`{"error": {"code": "not_found|bad_request|model_unavailable|internal", "message": "...", "detail": {}}}` with a
matching HTTP status. `model_unavailable` (503) names the model and chip.

## Added after v1 (all live on 8710)

### Samples, music
- `GET /api/samples/{id}/verify[?refresh=1]` → VGGT verification of a sample clip (cached): `{sample_id, kind, status, score, details {views, reproj_rel, depth_stability, camera_drift, static_pixels}, times, pointcloud, points}`. `smp_fake` (AI-made) is `suspect` (0.24); the real samples are `verified` (0.90, 0.97). Point cloud format as `/api/skills/{id}/pointcloud`.
- `GET /api/music/intro` → `{audio, duration, model: "MiniMax Music 3", chip: 1, credit}`: an 8 s instrumental lesson intro (made once; credit line must be shown where it plays).

### Skills
- Skills carry `motion_thumb`: a motion-only preview (skeleton, hands, parts, gaze on a dark grid; no video pixels). Listings use it as `thumb`; never show `thumb` (a video frame) to buyers.
- `test: true` on skills titled "QA ..."; hidden from `/api/skills`, `/api/learn/lessons` and `/api/exchange/listings` unless `include_test=1`.

### Quality and safety audit (use case 5)
- `POST /api/skills/{id}/audit` multipart `file` (a worker's recorded run), `worker` (name) → `{job_id, audit_id}`; the job's stages are `decode, perceive, align, report`.
- `GET /api/skills/{id}/audits` → `[{id, worker, created_at, summary, narrative, video}]`.
- `GET /api/skills/{id}/audits/{audit_id}` → `{id, skill_id, worker, video, created_at, narrative, summary {steps_total, done, out_of_order, missing, gaze_checks_ok, score}, steps: [{index, title, status: "done"|"missing"|"out_of_order", score, expert_seconds, run_t: [start, end], run_seconds, gaze_check {expert_looked_at: [..], worker_looked_at: [..], ok}}]}`; a missing step has no run_t, run_seconds or gaze_check.
  `narrative` is written from that table: the steps done in order, out of order and not found, the slowest step against
  the expert (1.5× and 3 s more), and the gaze checks missed; then one sentence of coaching from the LLM, kept only if it
  claims nothing the table does not show (no LLM: the facts alone).

### Multilingual lessons (use case 6)
- `GET /api/learn/lessons/{skill_id}?lang=es|fr|de|zh|ja|ko|pt|hi` → the same lesson with translated title, summary, steps, quiz and safety (gpt-oss-20b, cached). Narration in that language is spoken in the background: `narration_audio` is null until it is ready (poll, or play `POST /api/speech/tts` meanwhile). The response lists `languages`.

### Reflex glove
- `GET /api/reflex/status` → `{connected, url, mock, state, command, movement, fingers}`.
- `GET /api/skills/{id}/fingers[?step=N&hand=left|right]` → `{fingers, hand, frames: [[t, thumb, index, middle, ring, pinky]], fps}` (curls 0 open .. 1 closed).
- `GET /api/skills/{id}/reflex.py[?step=N&speed=1]` → a Reflex movement file (download).
- `POST /api/reflex/guide {skill_id, step_index?, speed?, url?}` → teaches and plays the movement on a Reflex backend, or `{connected: false, steps, seconds}` for the virtual glove. `POST /api/reflex/stop`.

### Box
- `GET /api/box` also returns `speech_queue: {listen, interactive, batch, busy}` (the chip-1 voice gate).

## v2

The contract between the v2 parts is `.orchestration/v2/CONTRACT.md`; this section documents what is
implemented. Everything above still works.

### Health and identity
`GET /api/health` → `{"ok": true, "version": "2.0.0b1", "home": "/home/<user>/.tt-robotics", "data": "/home/<user>/.tt-robotics/data",
"recipe": "default", "pid": 41233}`. Cheap: no model probes. `home` tells this app from another checkout's; `data` (absolute)
is where its skills, jobs and datasets live (`TT_ROBOTICS_DATA`, else `$TT_ROBOTICS_HOME/data`).

### Skill content
- The writer's task goal is the user's title (`title` once the user set it, else the title given at ingest);
  placeholders ("New skill", "Untitled", a file name) are not goals. Steps are written toward the goal; when it
  says check, inspect, verify, test or sort, the steps are checks.
- A run of repetitions (five flowers into a vase) is one step that says how many and what changes, and no two
  steps share a why. If the writer still copies a why onto consecutive repetitions, they are merged into one
  step titled with the count ("Insert flower (5×)").
- `object_names` `{"<detector label>": "<what it is>"}`: the names the writer gave objects from the goal and the
  scene (`{"cup": "candle jar"}`). Steps, the SOP and `robot.program` use the names; tracks keep the labels.
- `checks` `[str]` (at most 8): what to look for and what passes, written when the goal is a check. The SOP's
  "Check your work" list uses them.
- `written_without` `[str]` (DECISIONS 40): `["llm"]` when the writer fell back because the language model did not
  answer: the steps are the timeline's drafts and the title is a placeholder. The skill step's `summary` says so and its
  command (`tt tacit skill process <skill>`) is the way out; a later run with the model answering clears it. Nothing
  re-runs the writer by itself (the expert may have edited the steps). `[]` otherwise.

### Jobs, logs and commands
Every long action is a job. The snapshot (`GET /api/jobs/{id}`, and every snapshot on `WS /ws/jobs/{id}`):
```json
{"id": "job_9f2a1c3b", "kind": "process", "skill_id": "sk_ab12cd",
 "status": "queued|running|cancelling|done|failed|cancelled", "progress": 0.42, "stage": "perceive",
 "stages": [{"name": "decode", "label": "Decode the video", "status": "done", "progress": 1.0, "ms": 812,
             "detail": "1280x720, 38.0 s", "cli": null},
            {"name": "verify", "label": "3D check", "status": "pending", "cli": "tt tacit skill verify sk_ab12cd"}],
 "cli": "tt tacit skill process sk_ab12cd", "argv": ["tt", "tacit", "skill", "process", "sk_ab12cd"],
 "log_tail": [{"n": 1, "t": 1796058925.55, "level": "info", "text": "▸ Decode the video: transcode for the browser"}],
 "error": null, "result": {},
 "created_at": "2026-11-30T17:15:25Z", "started_at": "2026-11-30T17:15:25Z", "finished_at": null}
```
- `cli`/`argv`: the exact command that does what the job does (null for v1 robot jobs, which have no
  single equivalent); `stages[i].cli` when that stage also runs alone. Stage `status` adds `skipped`,
  `failed` and `cancelled`.
- `log_tail`: the last 50 log lines. A log line is `{"n", "t" (unix seconds), "level": "info|warn|error", "text"}`;
  `n` counts from 1. Stage starts and ends, progress details (at most every 2 s) and records of the
  `tt_robotics`/`tt_robotics_sim` loggers made while the job runs are log lines. The whole log is in
  `<data>/jobs/<id>.jsonl`.
- `error`, when failed, is a failure card (tt-cli's shape):
  ```json
  {"cause": "VGGT-1B on chip 0 is not answering", "detail": "connection refused",
   "evidence": "log line 14: ModelUnavailable: VGGT-1B (chip 0) is unavailable: connection refused",
   "log_line": 14, "traceback_path": "/home/<user>/.tt-robotics/data/jobs/job_9f2a1c3b.traceback.txt",
   "consequence": "The job stopped at “3D check”; the 1 stage after it did not run.",
   "actions": [{"label": "See what each chip serves", "kind": "command", "command": "tt tacit status"},
               {"label": "Run it again", "kind": "retry", "command": "tt tacit skill verify sk_ab12cd"},
               {"label": "Read the log", "kind": "log", "command": "tt tacit logs job_9f2a1c3b"}],
   "log_path": "/home/<user>/.tt-robotics/data/jobs/job_9f2a1c3b.jsonl"}
  ```
  `kind` is `command`, `retry`, `log` or `link` (with `href`). `evidence` is one line: the job's own error
  log line and its number (`log_line`); the Python traceback is not in the job log but in
  `traceback_path` (and the app's log). A job cut short by a restart fails with the cause "The app
  stopped while this job ran". Text logged with several lines becomes several log lines.
- `WS /ws/jobs/{id}` sends the snapshot on every change and, between snapshots, typed events:
  `{"type": "log", n, t, level, text}`, `{"type": "step", key, state: "start|done|fail|skip", label, detail}`,
  `{"type": "progress", key, done, total, unit}` (`unit` `"fraction"` with `total` 1 when a stage gives
  no count) and `{"type": "error", ...the failure card}`. Snapshots have no `type`. The socket closes
  after the snapshot with a final status (`done`, `failed`, `cancelled`).
- `GET /api/jobs?kind=&skill_id=&status=&limit=50` → snapshots newest first, without `log_tail`;
  `kind` and `status` take comma-separated lists; `limit` at most 500.
- `GET /api/jobs/{id}/log?after=<n>&limit=1000` → `{"lines": [line, ...], "next": <n>}` (lines with `n > after`;
  pass `next` as `after` to continue). Works for finished jobs and after a restart.
- `POST /api/jobs/{id}/cancel` → the snapshot with `status: "cancelling"` (then `cancelled` on the socket);
  a job that had not started is `cancelled` at once. 409 `not_running` when it already ended, 404 when unknown.
- A job that was running when the app stopped is `failed` at the next start: its log gains the line "Interrupted:
  the app stopped while this job ran; run its command again" (level `error`), the stage it was in is `failed`,
  and its card cites that line and says what did not finish ("“Train” did not finish; Export did not run.").
- `POST /api/skills/{id}/process`, `/verify` and `/audit` also return `command` (the job's `cli`).
- New job kinds (robot): `task_check`, `dataset`, `train_v2`, `eval`, `export`, `deploy`, `soak`; and `run`
  (a skill's remaining steps, below).
- Test-only fault switch: `TT_ROBOTICS_FAULT=<kind>[,<kind>…]` in the app's environment when it starts makes
  every job of those kinds fail when it starts its first stage (a job without stages, before its work),
  with the card cause `injected fault (TT_ROBOTICS_FAULT)`. The job's own failure handling runs (a faulted
  `process` job leaves its skill `failed`). Off unless set; `tt-robotics up` and tt never set it.

Commands come from one renderer, `tt_robotics.commands` (CONTRACT 2c): `render(verb, *args, **opts)` gives
`{"command": "tt tacit train ds_8k2m --steps 20000 --seeds 3", "argv": [...]}` (`seeds=3` → `--seeds 3`,
`True` → a bare flag, `None`/`False` dropped, lists joined by commas, `snake_case` → `--kebab-case`;
`command` is `shlex.join(argv)`), and `render_tt(...)` the same for `tt serve …`, `tt model …`.

### Pipeline steps
- `GET /api/pipeline` → the box: `setup` (`tt tacit setup`), then one `serve` step per model group with
  its `tt serve <bundle or manifest> --device-id N --port P [--profile p150] --detach` (also `group`,
  `bundle`, `optional` and the board `state`; `logs_command` is `tt model logs …`, `cancel_command`
  `tt model stop …`). The status comes from the board (cached 4 s): `ready` → `done`, `booting` →
  `running` ("Booting · k of n answering"), `blocked` → `failed` (the summary names the holder), `absent`
  → `idle`. `requested` says whether anyone asked for the group: every group once `demo up` ran in this home
  (until `demo down`), else the ones `serve --stack` started. A group nobody asked for that does not serve is
  `idle` and "Not started", never `failed`: the reference app's models were not started, nothing is down (tacit#9).
  `held_by` names what another container serves on the group's chips. The setup step is `done` when the
  MediaPipe models and every required sample are present.
- `GET /api/skills/{id}/pipeline` → that skill's steps in order: `skill`, `task`, `dataset`, `train`,
  `eval`, `export`, `deploy`. The `skill` step also carries `run_all: {command, argv, run: {method, path,
  params: {preset: "realistic", from}}}` for "Run remaining steps": `from` is the first of skill, task,
  dataset, train, eval that is not `done` (null when the skill is unprocessed or every one is done), and
  `command` is the `tt tacit run …` that starts the same job.
- `POST /api/skills/{id}/run` `{preset: "quick"|"realistic" (default), from: "skill"|"task"|"dataset"|"train"|"eval"|null}`
  → `{job_id, command}` (DECISIONS 29): one `run` job, `cli` = `tt tacit run <skill> --preset P [--from S]`.
  Its stages are `skill, task, dataset, train, eval`; the steps before `from` are `skipped` (with `from`
  null, the skill step is skipped when the skill is `ready`). Each step runs as its own job, started
  through the same route as the step's own `run`; the stage gets that child's `job_id` and its `cli` once it
  starts, and the run's log carries the child's lines indented. `from: train` uses the skill's newest
  dataset, `from: eval` its newest trained run. The result: `{skill_id, preset, from, jobs: {step: job_id},
  task_check, dataset_id, run_id, eval_id}`. A step that fails stops the run with a card naming the step
  (`cause: "Train a policy failed: …"`), that step's log, and `tt tacit run <skill> --from <step>`; a task
  the scripted expert cannot do stops before the dataset. Cancelling the run cancels the step it is on.
  400 for a bad preset or step; 404 for an unknown skill; 409 `busy` (`detail.job_id`) while another run
  of the skill is going, 409 `not_ready` (`detail.next_step`) when `from` needs a dataset or a policy that
  does not exist yet.
- Each step: `{"key", "title", "description", "command", "argv", "runs_on": "cpu|chip:N|chips:A-B|gpu-host",
  "status": "idle|queued|running|done|failed|cancelled|skipped", "job_id", "summary",
  "run": {"method": "POST", "path": "/api/…", "params": {defaults}}|null, "logs_command", "cancel_command"}`.
  The UI runs a step by sending `run.params` (edited) to `run.path`, and shows `command` exactly as given.
  `command` is null when the step needs something that does not exist yet (a dataset, a policy).
- `POST /api/pipeline/preview` `{skill_id|null, key, params}` → `{command, argv, unrendered, missing}`: the
  command the step would run with these (edited) params, rendered by `tt_robotics.commands` through the CONTRACT 4
  grammar (`commands.GRAMMAR`: which API params are positionals and which are flags). Unedited params give
  the step's own `command`. `unrendered` names edited params the grammar has no flag for (they still reach
  the job); `missing` names positionals nobody knows yet (then `command` is null). 400 for an unknown step,
  404 for an unknown skill.
  Key `ingest` with `skill_id: null` (DECISIONS 32) previews New skill: `params {source: upload|sample|live,
  video, sample_id, title, expert, consent}` → `tt tacit skill ingest <video> [--title T] [--expert NAME]
  [--consent]`. A sample renders the path `tt-robotics demo setup` stored it at, an upload the file's name; no file
  yet gives `missing: ["video"]`; `source: live` gives `command: null` and `note` ("live capture runs in the
  browser; the CLI ingests a recorded file"). 404 for an unknown sample.
  Key `audit` with a skill (Skill → Audit) previews the check of a worker's run: `params {video, worker}` →
  `tt tacit audit run <skill> <video> [--worker NAME]` (the file's name; no file yet gives `missing: ["video"]`).
  The robot steps come from the robot part (`tt_robotics.robot.api.pipeline_state`). If it raises, the page
  still answers: every robot step is `failed` with the summary `Robot state unavailable: <error>`.

### The tt contract (`tt-robotics recipes`, `status`, `up`, `down`, `vision build`)
tt-cli runs these; their JSON is pinned by `tests/contract/` (which writes `recipes.json`, `status_up.json`
and `status_down.json` for tt-cli's fakes). Progress and failure cards go to stderr; with `--json`,
stdout holds only the JSON. Exit 0 ok, 1 error.

- `tt-robotics recipes --json` → `[recipe]`, no network and no probes. A recipe: `{name, default, path,
  description, requires {arch, chips}, bundles, groups: [{name, bundle, source: local|hub, manifest_name,
  profile, chips, container, ports, status_url?, manifest?}], models: [{name, roles, model, bundle, url,
  health, chips, cohosted_with}], ui: true, app_port}`. Recipes are TOML in `tt_robotics/_recipes`
  (`backend/tt_robotics/recipes` in a checkout); `--recipe` takes a name or a path.
- `tt-robotics status --json` → `{version, home, recipe, ready, degraded, docker, app: {running, pid, url, healthy},
  groups: [{name, title, bundle, state, chips, container, optional, started_by_tt_robotics, members: [{name, key,
  model, url, ready}], blocked_by?}]}`. Probes time out after 2 s; exit 0 even when nothing runs. Each group and `app` also carries `started_by_tacit`, the same flag
  under its old name, for the tt-cli versions that read it (`backend/tt_robotics/_legacy.py`). A group is
  recognised by its container name `tt-model-<manifest_name>-<profile>` on the group's chips, never by
  the manifest path it was served from or the image's `.repo` label. `state`: `ready` (every member
  answers its health URL and, for a co-host, its status port says ready), `booting` (our container runs,
  not ready yet), `absent`, `blocked` (another container holds a chip, the same bundle runs on another
  chip, or a member port answers with no container of ours; `blocked_by` says which). `ready` at the top
  is every required group ready and this home's app healthy; `degraded` is true when an optional group
  (DECISIONS 22: `optional = true` in the recipe; the default recipe marks `gr00t`) is not ready.
- `tt-robotics up [--recipe R] [--port N] [--wait 1800]`: refuses before doing anything if a group is blocked;
  says "already running" if every group is ready and the app answers; otherwise reuses the groups that
  run, builds the local vision group if it is absent and not built, serves the absent groups in parallel
  (`tt-model serve <bundle or manifest> --device-id N --port P [--profile p150] --detach`, with
  `TT_ROBOTICS_TT_MODEL`), waits for the booting ones, then starts the app detached (8710, or the next free
  port unless `--port`; another TT-Robotics home on the port counts as taken). If a group does not come up it
  stops only the groups this run served that are not ready, keeps the rest, and does not start the app.
  An optional group is served (or reused) but never waited for; if it is blocked or its serve fails, `up`
  says so and carries on. A recipe lists `optional` per group in `tt-robotics recipes --json`.
- `tt-robotics down [--keep-models]`: stops the app (after checking the pid is TT-Robotics' and answers for this
  home) and the groups `up` served; groups that were already running are left running. Idempotent.
- Provenance is `$TT_ROBOTICS_HOME/run/state.json`: `{recipe, recipe_path, groups: {name: {container,
  started_by_tt_robotics, target, started_at}}, app: {started_by_tt_robotics, pid, port, url}}`. The app writes
  `run/app.json` (`{pid, host, port, url, home, version, started_at, log}`) while it runs.
- `tt-robotics vision build [--force]`: pulls the four member images the recipe pins (`tt-model pull
  <bundle>@<revision>`, only those docker lacks), builds the co-host image and renders
  `$TT_ROBOTICS_HOME/build/cohost-vision/tt_kernel_manifest.json`; a second run with the same inputs does nothing.

### The `tt-robotics` command line (CONTRACT 4)
`tt-robotics` is the console script of the `tt-robotics` distribution; tt forwards `tt tacit <verb> …` to it.
- The app: `serve` (foreground), `up`, `down`, `status`, `recipes`, `vision build`, `setup`, `open`.
- The pipeline (HTTP clients of the running app): `skill ingest|list|show|consent|process|verify`,
  `run <video|skill> [--preset realistic|quick] [--from STEP] [--detach]` (uploads a video first, then starts
  the `run` job above and follows its one log), `jobs`, `logs <job> [--follow]`, `cancel <job>`,
  `audit run|show`, `lesson list|show`, and the robot verbs `task`, `dataset`, `train`, `eval`, `export`,
  `deploy`, `sim` (the robot part's, in `cli/robot.py`).
- The app is found at `TT_ROBOTICS_URL`, else `$TT_ROBOTICS_HOME/run/app.json` (written by `tt-robotics serve`), else
  http://127.0.0.1:8710 (DECISIONS 19). An app that does not answer is a failure card naming how to start it.
- Progress and failure cards go to stderr. A command's result goes to stdout: tables, `tt-robotics logs` (so
  `tt-robotics logs <job> > job.log` keeps it), and with `--json` only the JSON (`{"ok": false, "error": card}`
  on failure). A verb that starts a job follows its log until it ends (`--detach` returns at once); a failed
  job ends in its own failure card. Exit codes: 0 ok, 1 error, 2 usage, 7 unsupported (with the next step),
  130 when you stop following (the job keeps running).
- With `TT_ROBOTICS_FRONTEND=tt` (set by tt), hints name `tt launch tacit` and `tt tacit …`; otherwise `tt-robotics …`.
- `tests/contract/test_fixtures.py` checks that every name tt forwards exists; `tests/contract/test_grammar.py`
  checks `commands.GRAMMAR` (the preview's grammar) against the real verbs and flags.

### People, consent and the box (CONTRACT 2b)
- The expert and the trainee are free-text names (personas leave the UI). A name becomes a person
  `x_<slug>`, so lists and progress show it; skills keep the `expert` object `{id, name, title}` both web
  UIs read. `POST /api/skills` takes `expert` (a name) and `consent` (truthy) in the multipart form or the
  JSON body; `PATCH /api/skills/{id}` takes `{"expert": "Name"}`; `POST /api/learn/sessions` takes
  `{"trainee": "Name"}` (and returns `trainee_id`); `X-TT-Robotics-User` keeps working for old clients.
- `consent` on a skill: `{"motion_data": bool, "video": bool, "by": name|null, "at": time|null}`, with
  the v1 keys (`motion`, `raw_video`, `signed_by`, `signed_at`, `gaze`, `voice_text`) mirrored. A new skill
  has no consent until it is given (at capture, or `PATCH {"consent": {"motion_data": true, "by"?}}`;
  `by` defaults to the expert). Exporting a person's motion calls `tt_robotics.people.require_consent(skill)`,
  which answers 409 `consent_required` (`detail.skill_id`, `detail.fix`) when `motion_data` is false.
  CLI: `tt-robotics skill ingest <video> --expert NAME --consent`, `tt-robotics skill consent <skill> [--by NAME] [--revoke]`.
- `GET /api/box` adds `host_load: {cpu_pct, ram_pct, ram_gb (total), cpus}` (`host` stays the hostname,
  DECISIONS 16), `devices: [{index, board_type, temperature_c, power_w, aiclk_mhz, voltage_v, source}]`
  and, per chip, `served_by: {bundle, container (when its container runs), started_by_tt_robotics}`,
  `serve_command` (the `tt serve …` for its group), `recipe_group`, `optional` and `requested` (as on the
  pipeline's serve steps). Devices are read from
  `/sys/class/tenstorrent` and hwmon only: `tt device status` opens the devices through tt-smi and can
  block behind a chip another process holds, so the app never calls it. A value the firmware does not
  report (0, as power and voltage on these p300c cards) is null. `ps_command` is `tt model ps` (what serves
  each chip, from a terminal), rendered by `tt_robotics.commands`.

### Robot v2 (simulation)
The realistic robot pipeline: task, dataset, train, eval, export, deploy. Every number is
from simulation (MuJoCo Franka Panda on the CPU). The v1 `/api/robot/...` routes above still work.

Each stage is a job (kinds `task_check`, `dataset`, `train_v2`, `eval`, `export`) on the `robot` lane:
one CPU-heavy robot job runs at a time (v1 train and evaluate included) and the others wait as
`queued`. Jobs carry their `tt tacit …` command (`cli`, `argv`), log lines, and stop on cancel.
Artifacts live under `<data>/skills/<skill_id>/robot/`: `task.json`, `task_check.json`, and
`{datasets/ds_*, runs/tr_*, evals/ev_*, exports/ex_*}/manifest.json`. A manifest exists from the moment
the job is created (`status`: `queued`, `running`, `done`, `failed`, `cancelled`; also `job_id`,
`created_at`, `started_at`, `finished_at`, `error`); an app restart marks interrupted ones `failed`.

`Rate` = `{"k": 93, "n": 100, "rate": 0.93, "ci": [0.8626, 0.9657]}` (Wilson 95%).

- `GET /api/v2/robot/{skill_id}` → `{skill_id, program, task: {spec, hash, summary, saved, check}, datasets[],
  runs[], evals[], exports[], deploy: null, presets}` (manifests, newest first).
- `GET /api/v2/robot/{skill_id}/task` → the task spec (TaskSpec v1): saved `task.json`, else the defaults
  for the skill's current program. `PUT` validates and saves it (400 `bad_task` with the reason).
  ```json
  {"version": 1, "skill_id": "sk_…", "program": [{"op": "pick", "object": "bracket"}, …],
   "scene": {"robot": "franka_panda", "objects": [{"name": "bracket", "shape": "box", "size": [0.02, 0.02, 0.02],
             "mass": 0.06, "friction": 1.2}], "bins": [{"name": "left bin", "pos": [0.64, 0.17]}],
             "spawn": {"x": [0.32, 0.5], "y": [-0.24, 0.24]}},
   "randomisation": {"train": {"size_scale": [0.85, 1.15], "mass_scale": [0.5, 2.0], "friction_scale": [0.7, 1.3],
                               "bin_jitter_m": 0.02, "arm_noise_rad": 0.1, "latency_steps": [0, 1]},
                     "ood": {"spawn_margin": 0.25, "size_scale": [[0.7, 0.85], [1.15, 1.3]], "friction_scale": [0.5, 0.5]}},
   "observation": {"mode": "noisy_state", "pos_sigma_m": 0.005, "yaw_sigma_rad": 0.09, "latency_steps": 2,
                   "dropout": 0.02},
   "splits": {"train": 1000000, "val": [2000000, 50], "test_id": [3000000, 100], "test_ood": [4000000, 100]},
   "horizon_s_per_task": 15.0, "control_hz": 30}
  ```
  `randomisation.train` varies every train, val and test_id episode (part size, mass and friction scales,
  bin offsets, start noise, command latency in control steps); `randomisation.ood` overrides it for
  test_ood (a spawn ring outside the train region, part sizes outside the train range, slippery parts);
  `ood: null` means no test_ood split. `observation.mode` is `noisy_state` (perceived poses with noise,
  latency and dropouts; phase estimated) or `privileged` (exact, the oracle). What each means and where the
  simulation departs from a real Panda: `sim/SIM_CARD.md`.
  Splits are disjoint seed blocks: train seeds `1,000,000 + 10,007 × dataset_seed + i`, `val` (checkpoint
  selection only), `test_id`, `test_ood`. A task's `hash` (12 hex) covers everything but `skill_id` and is
  recorded in every dataset, run and evaluation.
- `POST /api/v2/robot/{skill_id}/task/check` `{"episodes": 20}` → `{"job_id"}`; result
  `{task_hash, splits: {train, val, test_id: Rate}, ok, reason}`: the scripted expert per split. `ok` is
  false below 50% on train (a policy cannot learn what its teacher cannot do).
- `POST /api/v2/robot/{skill_id}/datasets` `{"preset": "quick|realistic", "episodes", "workers": 6, "seed": 0,
  "source": "scripted|human|mix"}` → `{"job_id", "dataset_id"}`. Defaults: realistic 1,000 episodes, quick 200.
  `human` generates each episode from the expert's own motion (MimicGen-style, `tt_robotics_sim.mimic`): the skill's
  steps cut the twin's wrist path into reach and carry cycles, each new scene re-anchors one onto its part and
  bin, and only successes are kept; `mix` alternates scripted and human seeds. 409 `not_ready` (with
  `detail.next_step`) when the skill has no twin or its steps do not line up with its program (one step per
  pick-and-place task, or one cycle per step for a one-task program). The manifest adds `by_source: {scripted,
  human: Rate}` and `human: {skill_id, side, cycles, by_cycle: [Rate]}`, and the dataset keeps the source
  (`human_source.json`).
- `GET /api/v2/robot/datasets/{id}` → `{id, skill_id, task_hash, source, observation, episodes, kept,
  generator: Rate, frames, frames_all, robot_hours, episode_length: {min, median, max}, seed, seeds: {first,
  last}, formats: ["npz", "lerobot-v3"], lerobot_validated, validation: {lerobot: {ok, version, episodes,
  frames, errors}}, size_bytes, path, created_at, status, …}`. The LeRobot v3.0 dataset (`lerobot/`) has the
  successful episodes: `observation.state` (13: 7 arm joints, 2 fingers, TCP xyz, gripper yaw),
  `observation.environment_state` (7 per object: position, quaternion wxyz), `action` (8: 7 joint targets as
  commanded, gripper close).
- `POST /api/v2/robot/datasets/{id}/train` `{"preset", "steps", "seeds", "policy": "bc-mlp", "batch": 512,
  "lr": 0.001, "device": "cpu", "val_every": 1000, "sim_val_every", "sim_val_episodes", "sim_val_workers"}` →
  `{"job_id", "run_id"}`. Realistic: 20,000 steps × 3 seeds, simulated validation every 5,000 steps on 50
  `val` episodes; quick: 5,000 × 1, every 2,500 on 20. 409 `not_ready` until the dataset is done.
- `GET /api/v2/robot/runs/{id}` → `{id, dataset_id, policy, config, device, seeds, best: {seed, step,
  sim_val: Rate, val_loss, path}, seeds_summary: [{seed, best_step, best_sim_val, best_val_loss, final_loss,
  final_val_loss, checkpoints}], data: {train_episodes, val_episodes, train_frames}, params, files, status, …}`.
  The job's `result.metrics` holds the latest metric rows while it runs.
- `GET /api/v2/robot/runs/{id}/metrics` → `{"rows": [{seed, step, loss, val_loss, lr, sim_val_k, sim_val_n,
  samples_per_s}]}` (`val_loss` and `sim_val_*` are null on rows without them).
- `POST /api/v2/robot/evals` `{"skill_id", "target": "<run id>|scripted", "splits": ["test_id"], "episodes": 100,
  "workers": 6, "baseline": "scripted|<run id>"}` → `{"job_id", "eval_id"}`. Split names take `-` or `_`.
- `GET /api/v2/robot/evals/{id}` → `{id, target, baseline, task_hash, splits: [{name, n, k, rate, ci,
  baseline: Rate|null, paired: {diff, ci, mcnemar_p, table: {a, b, c, d}}|null, failures: {category: count},
  top_reasons: [[reason, count]], failed_seeds, time_to_success_s, tasks_completed}], episodes_url,
  failure_media: [], seconds, workers, status, …}`. `paired.ci` is Newcombe's interval for the paired
  difference; `mcnemar_p` is exact. Failure categories: `timeout_pick`, `timeout_place`, `dropped`,
  `wrong_place`, `incomplete`, `tracking`, `unreachable`, `sim_error`, `stopped`, `other`. `episodes_url`
  serves `episodes.csv` (split, arm, seed, success, steps, seconds, tasks_done, regrasps, category, reason).
  The eval also keeps the task it ran on (`task.json`).
- `POST /api/v2/robot/evals/{id}/watch` `{"split": "test_id", "seed", "arm": "target|baseline", "realtime": true}`
  → `{"run_id", "ws": "/ws/robot/<run_id>", "episode": <its episodes.csv row>}` (DECISIONS 38): re-runs that
  episode of a finished eval as it was evaluated (same split, seed, variation, observation noise and policy:
  the run's `best.pt` or the scripted expert) for the arm viewer. `WS /ws/robot/{run_id}` streams the usual
  `meta` (plus `episode: {eval_id, split, seed, arm}`), `state` at 30 Hz and `done`, whose `trial` is
  `{eval_id, split, seed, arm, matches, message, differences: [{field, evaluated, replayed}], evaluated}`;
  `message` is "matches the evaluated trial" or names what differs (success, steps, tasks_done, regrasps,
  reason). 404 unknown eval; 409 eval not done, skill not processed, or (an eval from before `task.json`) the
  task changed since; 400 a seed/arm/split the eval did not run.
- `POST /api/v2/robot/exports` `{"source": "<dataset id>|<run id>|<skill id>", "format": "lerobot|lerobot-v21|npz|mcap|onnx"}`
  → `{"job_id", "export_id"}`. `mcap` (ROS 2: `/joint_states`, `/tf`, `/tf_static`, `/tt_robotics/joint_command`,
  `/tt_robotics/gripper_command`, `/tt_robotics/phase`, `/tt_robotics/task`, `/tt_robotics/episode`; one file per episode) is validated
  by decoding every message back, and its manifest has `topics: [{topic, type, messages}]`; `onnx` takes a run
  (`policy.onnx` with the normalisation inside, plus `policy.onnx.json`) and is validated by ONNX Runtime
  against torch. `GET /api/v2/robot/exports/{id}` → `{id, source, format, files: [{path, bytes,
  sha256}], validation: {ok, detail}, status, …}`. A malformed request is 400 (404 for a missing source)
  whatever is installed; a well-formed one for a format whose package is missing is 501.
- A skill source (`sk_…`, research S0) exports the expert's own demonstration, never the video: `lerobot` /
  `lerobot-v21` (one episode at the capture rate, robot_type `human_hand`: `observation.state` = working hand's
  wrist x/y/z, orientation quaternion x/y/z/w and thumb-index aperture in metres; `observation.hand_keypoints`
  21 x 3; `observation.gaze_target`; `observation.tracked` [hand, gaze] = 0 where the last value is held;
  `annotation.step` = the step's index or -1; `action` = the next frame's state) or `mcap` (one
  `demonstration.mcap`: `/tt_robotics/hand/{left,right}/keypoints` PoseArray and `/tt_robotics/hand/{left,right}/wrist`
  PoseStamped, only in frames where that hand was tracked; `/tt_robotics/gaze/target` PointStamped;
  `/tt_robotics/detections` vision_msgs Detection2DArray in the video's pixels; `/tt_robotics/step` and `/tt_robotics/skill`
  String JSON; `/tf_static` twin → `camera_optical`). Positions are in the skill's twin frame (the camera's frame
  turned y up and z towards the camera, metres as estimated from one camera). Its manifest adds
  `demonstration: {frames, fps, side, tracked: {hand, gaze}}`. 400 for another format, 404 no skill, 501
  `include_video` or no mcap package, 409 not processed, no consent, or no twin (`detail.next_step`).
- `GET /api/v2/robot/artifacts/{id}/download[?file=<relative path>]` → a run's `best.pt`, else a zip (a
  dataset's `lerobot/`, an export's files), or the one file asked for.
- `POST /api/v2/robot/deploy` `{"run_id", "target": "cpu", "port": 21031}` → `{"job_id"}`: starts the policy
  server for the run (ONNX Runtime, one thread), waits for health, checks parity on 8 recorded observations and
  measures latency. `GET /api/v2/robot/deploy` → `{id, run_id, skill_id, target, url, port, healthy, running,
  parity: {ok, max_abs_err, tolerance, samples, backend}, latency_ms: {p50, p99}, ready_s, started_at,
  stopped_at, log, soak}` or `null`; `DELETE` stops it (only the process the app started). The server answers
  `POST /predict` `{"obs": [25 floats]}` → `{"actions": {"tcp_delta", "yaw_delta", "gripper"}, "action_horizon":
  10, "timing_ms"}`, `GET /health`, `GET /info` (schema, program, task hash, parity samples).
- `POST /api/v2/robot/deploy/soak` `{"minutes": 30}` → `{"job_id"}` (kind `soak`): closed-loop episodes on the
  task's test_id seeds against the deployed server; the result (and `deploy.soak`): `{seconds, episodes,
  success: Rate, queries, errors, timeouts, late, latency_ms: {p50, p99, max}, fallbacks, holds, lost}`.
- Training also takes `dagger` (rounds, 0-10), `dagger_episodes` (200) and `dagger_steps` (5,000): the policy
  drives fresh train episodes, the scripted expert labels every visited state, and the policy is fine-tuned on
  everything; the run's manifest gains `dagger: [{round, student_rollouts: Rate, labelled_frames, aggregate,
  sim_val, val_loss}]`.
- Not in this build yet, answered `501` `{"error": {"code": "unsupported", "message", "detail": {"next_step"}}}`:
  `gr00t` and `replay` eval targets, `gr00t` exports,
  `include_video`, `cameras`, `device: tt:N`, `policy: gr00t|act|diffusion`, deploy targets
  other than `cpu`. `test_ood` on a task with `randomisation.ood: null` is 400.

Every robot action route needs a processed skill (`status: ready`, DECISIONS 34): otherwise 409
`skill_not_ready` with `detail.next_step` = `tt tacit skill process <skill>`, and the pipeline's robot steps
are `waiting` ("Needs 01: process the video", no command, no run call). Exports also need the expert's
consent to motion data (409 `consent_required`).

`tt_robotics.robot.api.pipeline_state(skill_id)` gives the robot steps of `GET /api/skills/{id}/pipeline` (status,
job, summary, the CLI arguments and the run call with its defaults). The `tt-robotics` verbs `task init|check`,
`dataset build|inspect`, `train [--dagger N]`, `eval`, `export`, `deploy <run> [--soak 30m] | --status | --stop` are
clients of these routes; `tt-robotics-sim` runs the same pipeline without the app.

`tt-robotics sim serve <skill> [--endpoint tcp://127.0.0.1:5555]` serves the skill's task over ZeroMQ for an outside
controller and `tt-robotics sim check --endpoint …` checks a server (both need `pyzmq`, else exit 7). REQ/REP; each
message is a JSON header frame (`{"v": 1, "op": "info|reset|step|close", …}`) followed by float32 frames:
`reset {seed, split}` → `obs` (25) and `state` (15: TCP xyz, yaw, finger width, gripper command, 9 joints);
`step` with `action` (5: TCP target xyz, yaw goal, grip) → `obs`, `state`, `done`, `info` (`success`, `reason`
at the end). A failed request gets `{"ok": false, "error"}` and the server keeps serving. A remote episode equals
the in-process one bit for bit (both sides round to float32).
