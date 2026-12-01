# Tacit status

## v2 (in progress)

Updated: 2026-12-01 00:46 UTC by the lead (tacit-v2-lead)

**State: Phase 4. Every card's work is on main, history is cleaned (DECISIONS 24), and the final local release `v2.0.0b1` = `39835f2` is pinned in tt; qa runs its final walkthrough on it. `tt launch tacit` works on the real box, the content passes qa's checks on the real models, the robot pipeline reports honest numbers, and every page is rebuilt on Vesper. GR00T's bundle hangs on this box (yours to raise).** The plan is
`.orchestration/v2/PLAN.md` (Tacit on tt-cli: `tt launch tacit`, `tt tacit …`, a simple Vesper UI, a
realistic robot pipeline). Decisions with reasons: `.orchestration/v2/DECISIONS.md` (41). Interfaces:
`.orchestration/v2/CONTRACT.md`.

### What works end to end
- **`tt launch tacit` on the real box** (Done means 1, hardware steps H0-H8, H10-H17 all pass on Tacit `bde4172`
  with tt-cli's integration build): a cold launch stops nothing it did not start, serves vision in 37 s, speech in
  2 min 40 s and the LLM in 4 min 17 s, starts GR00T as optional and the app without waiting for it (4 min 26 s in
  all); a second launch says "already running" in 0.6 s; a lost group restarts alone; another model on a recipe chip
  or port is refused by name; a failed start rolls back only what it served; `tt launch stop tacit` stops what it
  started and leaves a model started outside Tacit serving. `tt model ps` shows every group on its chip. The real
  pipeline ran through `tt tacit … --json` (ingest, dataset, train, eval 20/20 with its interval, export validated).
  GR00T is the exception: it boots but never answers (DECISIONS 31), so "9 of 9 healthy" is 8 of 9 today.
  Evidence: `.orchestration/v2/evidence/cli/hardware.md`.
- **Tacit installs as one package** (app slice 1, 77a1fb3): a `tacit` wheel with the web UI, recipes and
  vision build inside; `tacit --version`, `tacit serve`; state under `TACIT_HOME`.
  Evidence: `.orchestration/v2/evidence/app/slice1-packaging.md`.
- **Jobs, logs, commands and pipeline steps** (app slice 2, 32dd9a1): every job carries the exact
  `tt tacit …` command from one renderer; log lines stored and streamed; cancel; tt-style failure cards;
  `GET /api/jobs`, `/api/jobs/{id}/log`, `/api/pipeline` (setup plus one `tt serve` step per group),
  `/api/skills/{id}/pipeline` (robot steps stubbed until the robot card lands). Evidence:
  `.orchestration/v2/evidence/app/slice2-jobs-pipeline.md`; lead smoke on a scratch home passed.
- **Failure cards can be checked on purpose**: `TACIT_FAULT=<job kind>` at app start makes those jobs
  fail through their real failure path (test-only, 89a3e98); a robot-side error shows on the robot steps
  instead of breaking the pipeline page.
- **The final local release installs through tt** (DECISIONS 15): `v2.0.0b1` = `39835f2` (main `fe2ea6d`, every
  card's work plus the built UI, after the history cleanup). tt's local supplement pins it; `tt tacit exec
  --version` installed it in one go (the install lock is in) and prints `tacit 2.0.0b1 (39835f2)`; served from a
  scratch home it answers `/api/health` and every page, and ships `notices.txt`. Never pushed. The tag is remade as merges land; nothing is
  pushed. Evidence: `.orchestration/v2/evidence/app/release.md`.
- **Tacit's side of the tt contract** (app slice 3, 8c61b69): `tacit recipes --json`, `tacit status --json`,
  `tacit up` (reuses running groups by container name, rolls back only what it served, starts the app
  detached), `tacit down` (stops only what `up` started; checks the app's pid and home before signalling),
  contract fixtures in `tests/contract/` for tt-cli's fakes, `tacit vision build` from pinned images, and
  the local release script. On the real box, reuse only: status matched reality, `up` reused three groups
  and started the app, a second `up` said "already running", `down` stopped only the app.
  Evidence: `.orchestration/v2/evidence/app/slice3-up-down.md`.
- **Setup and the command line** (app slices 4-5, 84b80f7): `tacit setup` fetches the MediaPipe models and the
  two Pexels samples pinned by sha256 in `assets.lock.json` (155 MB in 29 s, resumable, credits shown);
  the CLI finds the app, follows jobs live and ends failures in a failure card; app verbs `skill ingest|list|
  show|process|verify`, `jobs`, `logs --follow`, `cancel`, `audit`, `lesson`, `open`. On the real models
  `tacit skill ingest` of a 38 s clip gave a ready skill in 2 min 43 s, followed live. Evidence:
  `.orchestration/v2/evidence/app/slice4-setup.md`, `slice5-verbs.md`.
- **`tt tacit run … --preset quick` works end to end through tt** (qa, 178 s, every rate with its Wilson interval,
  eval paired against the scripted expert); now a Done 4 check.
- **Better skill content, one run job, New skill's command** (1c483cd, 6bfe983; checked on the real models below): the writer
  takes the title as the task goal, writes one step per run of repetitions with its own why, names objects from
  context and lists checks for inspections (qa's review); "Run remaining steps" and `tacit run` are one job with
  one log (DECISIONS 29, a CPU run passed: one log, 4 child jobs, 2 min 07 s); New skill previews its
  `tt tacit skill ingest` command (DECISIONS 32); the Box page answers while a model group is still loading.
- **Recipe-driven app and a tt-first quick start** (b39e93c): the backend takes every model's URL, chip and port
  from the active recipe (a different chip layout is a recipe change only); failure cards cite the job's own
  log line; `tacit logs` prints to stdout; the installed package includes ONNX and MCAP for robot export and
  deploy; README and OVERVIEW start with `tt launch tacit`.
- **One command from a video to an evaluated policy** (37c3ff6): `tacit run` (forwarded as `tt tacit run`) chains skill,
  task check, dataset, train and eval as jobs, showing each stage's command; a quick run on the CPU reached
  test-id 50/50 (Wilson 92.9-100). **Degraded mode is fast**: a model that refuses a connection is skipped for
  15 s instead of retried every frame, so processing a 38 s clip with no models takes 22 s instead of 238 s.
- **People, consent and the box** (app slice 6, 4d2b4cf): skills name their expert and lessons their trainee; the
  expert's consent (motion data, video, by, at) is stored and export can refuse without it (409); `/api/box`
  shows host load, per-chip temperature and clock from sysfs (never `tt device status`, DECISIONS 26) and who
  serves each chip with its `tt serve` command.
- **Robot Lab with honest numbers** (robot M1, f7fd487): task specs with seeded train/val/test splits, the
  realistic preset end to end on the CPU (1,000 demonstrations, 20k steps x 3 seeds, validation on held-out
  episodes): sort2 in 7.6 min, test-id 100/100 (Wilson 95% 96.3-100); kit3 in 10.5 min, 98/100 (93.0-99.4),
  paired against the scripted expert (-1 point, -5.8 to +3.2, McNemar p 1.0). LeRobot v3.0 and v2.1 datasets
  that LeRobot 0.7 itself loads; the whole pipeline runs through `tacit` verbs as jobs, including a deploy
  with parity 7.2e-7 and a soak. Upper bound for now: privileged observations, no physics variation; M2
  adds noise, variation and the held-out split. Evidence: `.orchestration/v2/evidence/robot/m1.md`.
- **A stuck GR00T no longer keeps the app down** (a38a649, DECISIONS 22): GR00T is optional in the default recipe;
  `tacit up` on the real box reuses vision, speech and llm, starts the app and reports GR00T as booting;
  `tacit status` says `degraded` (8 of 9 models). Edited pipeline steps preview their command through the
  one renderer (`POST /api/pipeline/preview`, DECISIONS 25). Evidence: `.orchestration/v2/evidence/app/optional-groups.md`.
- **Box page on the real API** (ui slice 2, 93ffeeb): chip cards with temperature and clock, the models table, and a
  serve panel per group with its exact `tt serve` command; optional GR00T shows as off with what still works.
  The web app reads jobs, live logs, pipeline steps, previews and robot v2 through one data layer.
  Evidence: `.orchestration/v2/evidence/ui/slice2/` (mock and `real/`). qa's re-review passes it; known: one long command is
  clipped and one column misaligned (fixes sent to `ui`).
- **The new web shell** (ui slice 1, 2698528): React 19.3 and Vesper 0.5.3 with TT Studio's tokens, light/dark/
  system theme, the Open WebUI-style sidebar and header, the seven routes and the v1 redirects, and the CLI
  step panel primitives (command block with a copy that works over plain HTTP, checklist, live log, log
  viewer, failure card). v1 pages sit in the shell as dark islands until each is rebuilt. Lead's gate run:
  typecheck, lint, unit 34, build, mock e2e 39 with axe light and dark. Evidence:
  `.orchestration/v2/evidence/ui/slice1/` (screenshots of every route and the primitives gallery).
- **Hardware step H0 passed**: the speech group stopped cleanly through `tt model stop` (35.6 s) and came back
  through `tt serve` with tt's cohost checklist (device, models loaded, compiled, traces, members serving,
  endpoint) in 3 min 40 s warm (917 s cold); `tt model ps` shows it healthy from its status port.
  Evidence: `.orchestration/v2/evidence/cli/hardware.md`.
- **`tt tacit …` works on this box for every session**: `env.sh` points tt at the local supplement
  (`~/.local/share/tacit-v2/supplement-local.toml`), which installs Tacit `39835f2` from this checkout until it is
  pushed (backups of the old pins next to it).
- **Eight of the nine models serve through tt** (all but GR00T; cli step 1): `tt serve … --detach` on
  tt-cli branch C with the cohost-capable tt-model; vision (chip 0, local build, 626 s cold), speech
  (chip 1, 917 s), llm (chip 2, 724 s); every member answers and `tt model ps` shows them healthy (lead
  checked 17:40). Evidence: `.orchestration/v2/evidence/cli/bringup.md`.
- **A video becomes a skill on the real models, from the CLI** (Done means 3, shape): `tt tacit skill ingest` on
  both real samples, 1 to 2.5 min per clip, every stage on its chip, 3D check verified (0.90-0.95). **Content now
  passes qa's three findings** (qa's review `.orchestration/v2/evidence/qa/reviews/content-done3.md`; app's re-run
  `.orchestration/v2/evidence/app/content-real.md`): the vase is one step, "Insert stems into vase", with its own
  why; "Check candle jars" has six steps with distinct titles and whys, the objects' real names (candle jar, bottle)
  and six checks with pass criteria in the SOP (6bfe983 asks once more when an inspection has none). The jars
  "Insert Jar into Jar" step now reads "Insert the item held in your right hand into the candle jar" (4a737c1,
  DECISIONS 35: an insert never names its container as what went in). Weak spots: an inspection's steps stay
  handling steps, and some checks go beyond what the clip shows. qa confirms with Done 3 on main next.
- **The robot pipeline under realistic conditions** (robot M2, a0124f4): noisy perception is the default and every
  episode varies part size, mass, friction, bin position, start pose and latency, with a held-out split the policy
  never trains or selects on. In distribution the policy stays near the scripted expert (sort2 98/100, kit3 94/100);
  **on held-out variation it does not generalise yet**: sort2 59/100 (Wilson 49.2-68.1) vs the expert's 97/100,
  paired -38 points (McNemar p < 0.001); kit3 76/100 vs 91/100 (-15, p = 0.003). DAgger was measured and made it
  worse with noisy perception (off by default). ROS 2 MCAP (2.45M messages round-tripped) and ONNX exports; a
  30-minute closed-loop deploy soak with 0 errors (p99 3.94 ms); consent gates every export (DECISIONS 30); robot
  steps wait for the processed video (DECISIONS 34); MuJoCo 4.0.1 for product, tests and numbers (DECISIONS 36).
  Evidence: `.orchestration/v2/evidence/robot/m2.md`, `sim/SIM_CARD.md`.
- **Watch a trial, export the expert's own motion, other simulators** (robot M3, d817ba0): "Watch trial N" re-runs
  one evaluated episode exactly and says whether it matches its recorded row (DECISIONS 38; 60 of 60 real sort2
  episodes matched, 16 failures among them); a skill exports as the expert's own demonstration (LeRobot v3.0/v2.1
  or ROS 2 MCAP, never the video, only with consent; a real skill loads in LeRobot 0.7); `tt tacit sim
  serve|check` serves a task over ZeroMQ, equal bit for bit to running it in process. **Not run, and said so**:
  the Isaac Lab scripts (no GPU on this box) and the GR00T baseline (DECISIONS 37). Evidence:
  `.orchestration/v2/evidence/robot/m3.md`.
- **Robot data from the expert's own motion** (robot stretch, a446617, DECISIONS 39): `--source human` generates
  demonstrations from the motion in the video (scripted stays the default). On the real vase skill 960/1000
  generate (Wilson 94.6-97.0) against the scripted expert's 911/1000; trained the same way on the same seeds, the
  two policies **do not differ measurably** (test-id 96/100 each; test-ood 62 vs 57, +5 points, -8.4 to +18.2,
  McNemar p 0.56). A skill whose steps do not line up with its program is refused with the reason. Evidence:
  `.orchestration/v2/evidence/robot/stretch.md`.
- **The plant's main pages** (ui slice 3, 548828f): Skills (TT Studio's table with status, pipeline dots and the
  newest robot result), each skill's pipeline with every step's exact `tt tacit` command and its results (loss
  curves, simulated validation per checkpoint, Wilson intervals, paired baselines, LeRobot validation, export
  files), "Run remaining steps" as one job, New skill (upload, webcam, sample, expert, consent, the equivalent
  command), and Runs (every job with its command and log). Checked against a copy of the box's real data.
  Evidence: `.orchestration/v2/evidence/ui/slice3/` (every route light and dark, `real/`). **On the real stack
  (qa's H9)**: 78 browser checks pass light and dark; every step's command equals the API's, the live log streams
  in the step panel, copy works over plain HTTP, failure cards hold on real data, and New skill turned an upload
  into a ready skill on the chips in 46 s. Open: New skill keeps the title as typed (app), a fast failure after
  Retry is announced as an alert, the Runs link's name, the cut landing page's videos in the build (ui).
  Evidence: `.orchestration/v2/evidence/qa/RESULTS.md` (H9). New skill now keeps the title as typed (16d39e1).
- **The demo layer is cut; the robot lives in the pipeline** (ui slice 4, 85174d0): landing, exchange, library,
  team, tour and the v1 skill page are gone (no `.mp4` in the build); the Robot Lab's parts are pipeline steps
  (the task's program and a preview of it in simulation, labelled as a preview; one cell per evaluation episode;
  the 3D rebuild); each step shows the command of the run that produced its results ("Last run") next to the
  editable command for the next one; MCAP and ONNX export with their refusals inline; the deployed policy server
  with Stop; qa's H9 findings fixed (alerts on fast failures, links named by page); README screenshots light and
  dark. Evidence: `.orchestration/v2/evidence/ui/slice4/`, `self-review.md`.
- **Watch a trial, soak a deployed policy, record with the webcam** (ui slice 5, e4e9ea8): Watch re-runs an
  evaluated episode and shows the backend's verdict ("matches the evaluated trial" on a real eval); the deploy
  step starts a soak with its previewed command; the webcam capture is rebuilt on Vesper, and the last v1 code is
  gone. Browser tests now pick their own port and never reuse another tree's server.
  Evidence: `.orchestration/v2/evidence/ui/slice5/`.
- **Lessons for new hires** (ui2 slice 1, c27a157): Lessons with "who is learning" and a Progress tab, and the
  Lesson player with its step rail, Watch and Practise, captions under the video, narration, the 3D view, "Ask the
  expert" (answers written by the LLM on chip 2 and spoken on chip 1), the quiz and a passed record. The Reflex
  glove, intro music, certificate art and the Team page are gone. Evidence: `.orchestration/v2/evidence/ui2/slice1/`.
- **Skill -> Lesson and Audit, and Settings** (ui2 slice 2, aaabea3): Skill -> Lesson with inline answers to the
  drafted whys and the work instruction; Skill -> Audit as a step panel that shows `tt tacit audit run …` before it
  runs; Settings (General, Box, Data, About) with backend-rendered commands and real paths only. Every page of the
  design brief is now rebuilt on Vesper except the webcam capture in New skill (ui, in progress). The v1 personas,
  the X-Tacit-User header and the exchange client are gone (ui2 slice 3, 1f15719).
- Tests on `main` (a446617): backend 219 passed (4 skipped) without the optional robot packages; contract 83; sim
  172 passed (6 skipped: LeRobot load and GR00T live) in sim's own locked project; web typecheck, lint, unit 57,
  build clean (on 1f15719, the last web change).
  Independent regression by `qa` on 32dd9a1: backend, sim, web typecheck/lint/build, mock e2e 27 and the
  v2 API acceptance suite (13 passed, 50 waiting on features, 0 failed); `.orchestration/v2/evidence/qa/RESULTS.md`.

### In progress (on branches, not merged)
- `cli`: **done**. Its last finding: two `tt` commands that both found Tacit out of date after a pin change
  reinstalled it into the same environment at once, and one failed to start it. Fixed on a new branch
  `jashan/tool-install-lock` (465c918: a per-tool lock around the reinstall; 2024 passed + the 2 accepted
  environment failures; integration 366c28f 2150 passed). tt-cli PRs A, B and C and the installer-test fix are ready to push, each with PR.md (testing
  tables include the hardware runs); H0-H8, H10-H17 and H19 pass on Tacit `bde4172` (above). The lead's final gate
  (20:48Z) matched every count: integration 2149, C 2055, A 2031, B 2086, fix 2018 passed, only the 2 accepted
  environment failures, no AI attribution. Phase 4 (lead): pin the final Tacit release in the supplement and in A/B.
- `app`: **done**. Its last fix (900e5eb, DECISIONS 40): a skill written while the language model did not answer
  says so on step 01 ("the steps are the timeline's drafts and the title is a placeholder") with the re-run, and
  a later good run clears it. Jobs interrupted before f9416c0 keep their old log without the reason line. Its card is otherwise complete (slices 1-9, handoff.md).
- `robot`: **done** (M1-M3 and the human-source stretch on main; the last fix, 8b11a3b: a redeploy waits for its
  own stopped server to release the port instead of calling it foreign).
- `ui`: **done** (slices 1-5 and the v2 demo script on main).
- `ui2`: **done** (slices 1-3 and qa's polish on main: About credits the footage and links the shipped notices).
- `qa`: **final pass on the final release 39835f2** (00:37Z; `.orchestration/v2/evidence/qa/SUMMARY.md`,
  `reviews/final-39835f2.md`): API 65 passed, 5 failed (all GR00T, Done 2), 3 skipped; Done 3 passes on the real
  models; Done 4 with the realistic preset: test-id 99/100 (Wilson 94.6-99.8) vs the scripted expert's 100/100,
  held-out 52/100 (42.3-61.5) vs 99/100; consent, LeRobot and MCAP exports, deploy, a 5-minute soak (619 episodes,
  0 errors) and a redeploy twice pass; DECISIONS 40 passes end to end; the browser walkthrough on the real stack
  100 passed, 0 failed (Watch on a real eval matches); the design rubric passes. Its regression rerun and suites
  merge next. Known small issues for a patch release (degraded mode only): a draft step title cut mid-word, "1
  steps", and the 7/9 banner naming only GR00T when the LLM is also down. Earlier, **on release 3bdf2bc**: Done 3 passes; Done 4 with the
  realistic preset passes with honest numbers (test-id 99/100, Wilson 94.6-99.8, vs the scripted expert's
  100/100; held-out 52/100, 42.3-61.5, vs 99/100); the consent checks pass; a 5-minute soak 0 errors; ui2's pages
  pass the design review with four small deviations (being fixed); the API suite 64 passed, 7 failed (5 GR00T,
  the redeploy race and an old interrupted job's log, both being fixed). Earlier, on main 548828f, **Done 3 passes on the real models** (the jars insert now reads "Insert item into jar";
  checks name jar integrity, insertion and stability), **the consent checks pass** on robot's merged code (dataset
  409, the CLI's card, a queued export stops when consent is withdrawn), **Done 4 passes** (quick preset: test-ood
  7/20, Wilson 18.1-56.7, against the scripted expert's 20/20, p 0.0002; MCAP read back; deploy and soak), and ui
  slice 3 passes the design suite (mock 88, real stack 83). Next: the realistic-preset Done 4 through tt on the
  release.

### What runs where
- tmux session `tacit-v2`: `super` (supervisor) and `qa` (its final walkthrough on the release, from 23:56Z, with
  its own app on a fresh home); every other card is done and its session has ended.
- Chips: all four with the lead. Vision on chip 0 (:21000-21003, status :21004), speech on chip 1
  (:21010-21012, status :21013), llm on chip 2 (:21020), all healthy in `tt model ps` (00:01Z); the app on :8710 is
  stopped (qa runs its own). Chip 3 free (GR00T down, DECISIONS 37).
- Disk: 93 GB free on `/` (the two GR00T images the team pulled for the revision tries are removed) (floor 60 GB; the team's caches are about 10 GB of it), down from 286 GB at 16:51 (bundle pulls, the vision build;
  the box is shared, other users' images and build cache are not ours to prune).

### Needs you
- **Push two small tt-cli fixes (ready, not pushed).** `jashan/tool-install-lock` (465c918, from origin/main, PR.md in
  `~/tt-cli-wt/tool-install-lock`): concurrent `tt` commands no longer reinstall a tool over each other after a pin
  change. And Branch `jashan/update-test-fake-installer` (781b357, from
  origin/main, PR.md in `~/tt-cli-wt/`): `tests/cli/test_self_update_cmd.py::test_update_refreshes_a_stale_cache_once`
  no longer runs the real tt-installer and firmware update (here it left a `tt-flash` blocked in the driver
  for 45 minutes; nothing was written, all chips still 19.17.1.0). 2018 tests pass plus the 2 known environment
  failures (DECISIONS 20, 23).
- **GR00T N1.7 does not boot on this box with any bundle revision.** `changh95/GR00T-N1.7-3B-p150` hangs at
  the same step (right after "convert Qwen3VlVisionModel: done", then no log line, no syscalls, no `/health`)
  with three revisions: b721b26 (Nov, chips 3 and 0, three boots), the v1-era d173d98ee2 (Sep 28) and the
  pre-megakernel 36a48f0767 (Sep 17, no megakernel DiT). 20 minutes each. So it is neither the megakernel, the
  chip, tt nor tt-model #181. What all of them share on this stack is the leading suspect: the bundle's tt-metal
  v0.79.0-dev20260914 against firmware 19.17.1. v1 ran GR00T here on 2026-10-27, so something on the box or in
  the bundle's base changed since. Tacit runs without it (optional); only the GR00T baseline waits. Yours: raise
  it with the bundle's author (changh95) with this evidence. Evidence: `.orchestration/v2/evidence/cli/bringup.md`,
  `.orchestration/v2/evidence/lead/gr00t-premk.txt` (DECISIONS 31, 37).
- **Report one bundle healthcheck upstream (minor).** `jashansinghTT/gpt-oss-20b-blackhole-fast`'s Docker
  healthcheck probes `127.0.0.1:8000`, so served on `--port 21020` Docker calls it unhealthy forever although
  it answers; tt and Tacit probe the real port, so nothing breaks.
- **History is cleaned; pushing is yours.** The qa run that sat in history is gone (DECISIONS 24: pack 514 to 270
  MiB, every tip tree identical; `.orchestration/v2/evidence/lead/history-cleanup.md`). A verified backup of the old
  history is `~/tacit-backup-20261130T2351Z.bundle`. `origin/main` (228c2d9) is an ancestor of main, so pushing
  main is a fast-forward; push the tag `v2.0.0b1` (39835f2) with it, then set `[tools.tacit] golden_version` in
  tt-cli PRs A and B to that commit. Every sha after 76d9b77 changed; old-to-new: `history-commit-map.txt`.
- The standing list (pushes, PRs, publishing, upstream merges) is in PLAN.md "Needs the user".

### Next
`qa`'s final walkthrough on the release (H9 on every page, Done 3, Done 4, consent, DECISIONS 40, redeploy, Watch),
Docs are current: README, SPEC's v2 note and the v2 demo script (docs/DEMO.md). Then the lead merges qa's suites,
writes the final STATUS and `.orchestration/v2/DONE`.

Watch: `tmux attach -t tacit-v2`, `deploy/team/v2/board.sh`, `python3 deploy/team/v2/peek.py <card> 20`.

## v1 (released 2026-10-27)

Updated: 2026-10-27 23:25 UTC by the lead (session tt-model-manager-4d)

**Open it:** http://127.0.0.1:8710 on this box (from a laptop: `ssh -L 8710:localhost:8710 <box>`).
Demo script: [docs/DEMO.md](docs/DEMO.md) (about 6 minutes). Why it matters: [docs/MOAT.md](docs/MOAT.md).

**State: released.** Every card is merged and the final build is live (backend deployed 22:32 UTC; web
rebuilt 23:20 UTC with footage credits). QA's end-to-end suites passed three rounds in a row in both the API
suite and the browser suite against the real deployment, 7/7 flows each (SPEC section 9), the last round on
the final build. Services run under systemd; the watchdog keeps them up. A 74 s showreel first cut is ready
for your review (no final render without you). No agent sessions are running; only the watchdog is.

### What works end to end (real hardware, nine models on four Blackhole chips)
- **Watch:** record live with a webcam or use a sample. Hands in 3D (HaMeR), gaze (Gaze-LLE) and parts
  (RF-DETR) are analysed at the camera's 10 fps on chip 0. The coach (gpt-oss-20b, chip 2) asks why after
  each step, out loud (S2 Pro, chip 1), and Whisper (chip 1) puts the answer on the step. The video becomes
  a skill: steps, the why, SOP, quiz, safety notes and a robot program.
- **Check:** VGGT (chip 0) rebuilds the scene in 3D. Real footage verifies (0.90 and 0.97); an AI-made clip
  is flagged suspect (0.23).
- **Teach:** lessons with a 3D twin of the expert, narration, 9 languages, practice with a live match score
  and hints, a voice tutor that answers from the expert's own explanations, a quiz and a certificate. Also a
  quality audit of a worker's run against the expert, and Reflex glove export plus a virtual glove.
- **Do:** Robot Lab trains a policy from 200 sim variations, 20/20 on the sample programs. Replay follows
  the expert's hands, and GR00T N1.7 (chip 3) drives the sim arm at 71 ms per decision (58 ms on the chip).
- **Earn:** Skill Exchange: consented listing → motion-only preview → license → pack (no video) → royalty
  ledger.
- **Box:** live view of all nine models, the chip each runs on, latency, device memory; busy shows as busy.

### Evidence
- QA: [.orchestration/evidence/qa/RESULTS.md](.orchestration/evidence/qa/RESULTS.md) (every run, with timings),
  FINDINGS.md (15 findings: 13 fixed and verified, 2 mitigated).
- Live speed: .orchestration/evidence/liveperf/ (5.8 → 10 fps, outputs identical).
- Sim and GR00T: .orchestration/evidence/sim/results.md. UI before/after: .orchestration/evidence/polish/.
- Tests: backend 55/55, sim 37/37 (+2 live GR00T), web mock suites 25/25, typecheck and lint clean.

### Known limits
- **Tutor voice:** S2 Pro speaks at 2 to 4× real time (slower when the box is busy). Text shows in about
  1 s. A new answer's voice starts 8 to 18 s later; questions asked before replay from cache in about 1 s
  (the demo's suggested questions are pre-voiced). Mitigations in place: interactive voice before batch,
  narration holds while someone talks, short first clause.
- Sim views render in software (this user has no GPU render access).
- Sample videos are Pexels/Pixabay stock footage, credited where they play; personas are fictional.

### How to run it
- `~/tacit/deploy/stack.sh status|up|down|restart-backend`; systemd user units `tacit-backend`,
  `tacit-models`, `tacit-watchdog.timer` (every 5 min: restarts what is down, writes the block below).
- Chips: 0 vision co-host (HaMeR :21000, Gaze-LLE :21001, RF-DETR :21002, VGGT :21003), 1 speech co-host
  (Whisper :21010, S2 Pro :21011, Music 3 :21012), 2 gpt-oss-20b :21020, 3 GR00T N1.7 :21030.
- E2E: `uv run --project tests/e2e pytest tests/e2e` (API) and
  `QA_WEB_URL=http://127.0.0.1:8710 scripts/e2e/ui.sh --no-merge --no-build` (browser).

### Needs you
- **Showreel first cut** for review: `data/showreel/first-cut.mp4` (74 s, 1080p, soundtrack made by MiniMax
  Music 3 on chip 1), previews in .orchestration/evidence/showreel/, every on-screen claim sourced in
  showreel/CLAIMS.md. Your two open choices (handoff in .orchestration/cards/showreel/handoff.md): the long
  opening (title at 22 s) and the soundtrack take.
- Reflex: running its code here was blocked by the auto-mode safety check (external code). To drive a
  glove, start Reflex yourself (`MOCK=1 ./application/dev.sh`); Tacit finds it at :8000 (or REFLEX_URL).
- MotionSites is on the free plan (3 prompts used): https://motionsites.ai/unlimited
- Optional: add user `jashan` to the `render` group for GPU rendering in the sim (system change, not done).

<!-- runtime:start -->
#### Runtime (watchdog, 2026-10-28T03:34:56+00:00)

| service | state | check |
|---|---|---|
| backend | up | http://127.0.0.1:8710/api/health |
| llm | up | http://127.0.0.1:21020/v1/models |
| speech | up | http://127.0.0.1:21013/ |
| gr00t | up | http://127.0.0.1:21030/health |
| hamer | up | http://127.0.0.1:21000/health |
| gaze | up | http://127.0.0.1:21001/health |
| rfdetr | up | http://127.0.0.1:21002/health |
| vggt | up | http://127.0.0.1:21003/health |

tmux sessions: drama3: 2 windows (created Mon Oct 19 07:45:00 2026); gptoss: 3 windows (created Tue Oct 13 04:19:04 2026); mm3: 1 windows (created Wed Sep  9 14:57:33 2026); tacit-models: 1 windows (created Tue Oct 27 18:33:23 2026); tacit-team: 8 windows (created Tue Oct 27 18:42:05 2026)
<!-- runtime:end -->
