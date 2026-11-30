# Handoff: app, slice 4 (setup) and slice 5 (CLI client and app verbs)

Branch `v2/app` at `3a84d1c`, 5 commits on main `8c61b69`:

```
3a84d1c Add tacit setup: pinned models and sample videos, fetched and cut
0574b17 Keep the title given to tacit skill ingest
db5ffe1 Add the app's verbs: skill, jobs, logs, cancel, audit, lesson, open
7f629f4 Add the CLI's app client and job follower
ea968c5 Add trimesh to the root dev group so the root env runs the sim tests
```

## What it gives
- **trimesh** in the root dev group (your 17:44 note): the root project env runs sim's web-asset tests.
- **backend/tacit/cli/client.py**: the app lookup of DECISIONS 19 (TACIT_URL, then run/app.json, then :8710),
  `call` (API errors and an absent app become failure cards; exit 7 for unsupported), `follow` (prints a job's
  log on stderr until it ends; a failed job ends in its own card, exit 1; Ctrl-C stops following, exit 130),
  `start`, `tt`, `run_verb`.
- **App verbs** (CONTRACT 4, DECISIONS 18): skill ingest|list|show|process|verify, jobs, logs [--follow], cancel,
  audit run|show, lesson list|show, open. `skill ingest --title` keeps the title (locked with PATCH; found on the
  real models, where the writer renamed it).
- **tacit setup** (slice 4): assets.lock.json pins the MediaPipe models and the two Pexels originals by URL, size
  and sha256, with credit, licence and how each sample is cut; downloads resume with Range, a wrong file is
  refused and deleted, clips and thumbnails are cut with ffmpeg, samples.json written, credits shown. The Pixabay
  clip is optional and skipped with a note (or used if saved by hand). `tacit up` runs setup when it is not done
  (samples only warn there). The setup step counts samples against the lock ("2 of 3 sample videos (1 optional
  skipped)", your earlier note). The lock ships in the wheel.

## Gate evidence
- `.venv/bin/python -m pytest backend/tests -q` → **121 passed**; `.venv/bin/python -m pytest tests/contract -q` →
  **31 passed**; `cd sim && ../.venv/bin/python -m pytest tests -q` → **37 passed, 2 skipped**.
- Real models: `tacit up` (reuse) + `tacit skill ingest` of a 38 s clip → ready skill in 2 m 43 s, followed live;
  jobs, logs, show, open; `tacit down` stopped only the app (evidence/app/slice5-verbs.md).
- Real `tacit setup` in a fresh home: 155 MB fetched, checked and cut in 29 s; second run fetches nothing; clips
  1280x720, 44.5 s and 38.0 s (evidence/app/slice4-setup.md).
- Release after slice 3: v2.0.0b1 = 04c9a97 (evidence/app/release.md). Re-run `deploy/release.sh --force` after
  this merge if the cli card's pin should carry setup and the verbs.

## For other cards
- robot: cli/robot.py keeps private copies of app_url/_call/follow (with app.json before TACIT_URL). It can import
  `app_url, call, follow, start, tt, run_verb` from tacit.cli.client and drop them.
- qa: `tacit skill ingest <video>` is the Done-means-3 CLI path; `tacit setup` gives the two sample videos.

## Not in this slice
- `tacit run` (skill then robot steps) waits for robot's v2 API on main; it is listed as not yet in the
  CONTRACT 4 name test, with the robot verbs.
- Slice 6 (expert/consent on skills, export gate, lesson trainee, /api/box devices, host_load, served_by) is next.
