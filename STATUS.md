# TT-Robotics status

> TT-Robotics was called Tacit until 2026-12-04 (`.orchestration/v2/DECISIONS.md` 43). The status below is the record
> as written on 2026-12-01 and keeps the old name, command (`tacit`), state directory (`~/.tacit`) and variables
> (`TACIT_*`). The old names still work: `backend/tt_robotics/_legacy.py` lists exactly what is kept and when to remove it.

## v3 round 2: an easy user flow (done)

Updated: 2026-12-14 20:38 UTC by the lead (tt-robotics-v3-lead)

**State: done.** The user tested v2.1.0b1 on 2026-12-14 and asked the team to fix what makes the flow hard for a new
user. Every fix is on main, released locally as `v2.1.0b2` (release commit
89faaab35692f84ac8874e42bd8e374de25b9ed5, main 4182d1a4 + the built web UI; D49), installed by the team's tt and running
as the one app on :8710. qa's final pass on the installed release, as a new user with the installed tt only: **SHIP**
(`.orchestration/v3/evidence/qa/final-r2/README.md`). ACCEPTANCE U1-U8: all PASS. Plan: `.orchestration/v3/PLAN.md`
"Round 2"; decisions v3 D37-D49; checks ACCEPTANCE U1-U8. Nothing is pushed.

**What a new user gets now (from a plain `bash -l`, no variable):**
- One home, `~/.tt-robotics`, and one app on :8710 that `tt robotics status`, `demo status`, `home` and `ui` all name;
  `ui` never starts a second app (`ui --replace` replaces another home's); an old `~/.tacit` is moved in by
  `tt robotics home migrate` with a backup, nothing deleted (this box was consolidated that way). U1, U2.
- `serve` checks the chip and port before anything starts: a held chip or port is refused naming the holder and the
  command that frees it (both holders when both are taken); with nothing asked it picks a free chip and port; `--dry-run`,
  GET `/serve/preflight` and POST `/serve` (409) say the same. Proven on chip 3 with X-VLA. U3.
- `tt robotics` alone prints a first screen: what runs on each chip, the web app's address, an `ssh -L` line over SSH,
  three commands to try; `--help` unchanged. U4.
- `demo ingest VIDEO` and `demo run SKILL` for the reference app's common path, every "Next:" line names them, the long
  forms still work. U5.
- The web UI's Serve dialog shows the preflight before Start (holders, stop commands, a Stop), Models names every chip's
  holder when none is free and shows the first screen's three commands to a newcomer. U6.
- Every user doc works from a plain shell: one home, the short verbs, the preflight as real output, the `ssh -L` line,
  how to get `tt robotics` before tt-cli's release. U7. Tests leave the tree clean, no `cache/` in the checkout. U8.

**Suites:** main (the release's base + qa's tests): backend 653 passed, 1 skipped; contract 99; web vitest 108; mock
smoke 172/172. On the release through the installed tt (qa): tests/e2e/v3 57 passed + 3 sim passed, 8 skipped (reasons);
web/e2e/v3 30/30 light and dark; web/e2e/v2 97 passed, 25 skipped (reasons).

**Needs you (the planning session / the user):**
1. Push TT-Robotics main and the tag `v2.1.0b2` (a fast-forward from GitHub's main 82ee28cd). The box's host name is out
   of every unpushed commit and both release tags (D48: filter-repo on a fresh clone, limited to commits after 82ee28cd
   so pushed ids are kept; the v2.1.0b1 tag now points at b203bcb). Checked: 0 host names, 0 of the box's LAN address,
   0 of the SSH client's in `origin/main..main` and `..v2.1.0b2`. Docker's default bridge address (172.17.0.x) stays in
   17 old evidence logs because it is the same on every Docker host (D48 amended): say if you want it scrubbed too.
2. Push tt-cli `jashan/tt-robotics` 09a2782 to #163 (one line: the pin to 89faaab; a fast-forward on 22afce2; tt-cli
   suite 2265 passed, 11 skipped, 1 failed = main's own :3080 test) and mark #163 ready.
3. Review the release post draft (687.4) and paste the round-2 sections of the ticket notes into Jira.

**Follow-ups (not in v2.1.0b2):** `demo run ""` prints a raw 405 instead of a usage error (qa R2-F2); six quoted outputs in
the docs still show `2.1.0b1 (15b5f50)`; docs/API.md renders its examples as `tt tacit …`; the "Next:" line after
`demo up` prints the sample's full path; TESTING.md uses old names; Models shifts as it loads (CLS 0.147, from round 1)
and the Serve dialog grows on a bundle's first preflight; a backend started without tt renders commands as
`tt-robotics …`.

**Runs where (20:38 UTC):** the team's tt (integration 8f67ccb: tt 1.3.1 + the 09a2782 pin) runs TT-Robotics 2.1.0b2
(89faaab); the one app runs on http://127.0.0.1:8710 from `~/.tt-robotics`; chips 0-2 the reference stack (vision,
speech, LLM), chip 3 X-VLA, all answering and left running. `~/.tacit-backup-20261214T190420Z` and the old demo home
are kept as backups. No team worker runs.

## v3: the `tt robotics` experience (done)

Updated: 2026-12-11 00:33 UTC by the lead (tt-robotics-v3-lead)

**State: done.** The team's part of every ticket of DEVSTACK-673 (674-687, 706 without the org move) is built,
merged and checked end to end from the terminal and the web UI on this QuietBox 2. All eight cards are done. Main holds every card's work;
the local tag `v2.1.0b1` = `1e4a07f` (main 2e3d9d5 plus the built web UI; D34) is what ships, and nothing is pushed.
The team's tt installs exactly that release; tt-cli's branch `jashan/tt-robotics` pins it (3deb3b0, not pushed).
qa's final pass on the release: **SHIP** (`.orchestration/v3/evidence/qa/final/README.md`). ACCEPTANCE: 76 of 82 rows
PASS; the other 6 are yours or not possible here yet (678.2, 678.4 publish, 678.5, 706.1: yours; 683.4: tt-model-manager's
`tt model check`; 686.2: no VLA fine-tuning on Tenstorrent hardware yet). Plan, decisions (36), contract, checks:
`.orchestration/v3/{PLAN,DECISIONS,CONTRACT,ACCEPTANCE}.md`. Ticket notes to paste into Jira, one per ticket:
`.orchestration/v3/tickets/`.

**Works end to end (in the release v2.1.0b1, through the team's tt):**
- `tt robotics …` through tt (integration tt `~/.local/share/tt-robotics-v3/bin/tt`: tt-cli `jashan/tt-robotics` + #139,
  TT-Robotics v2.1.0b1): `tt --help` lists `robotics`; its help is TT-Robotics' own, in stage order. 675.1.
- `tt robotics list`: tt's catalog filtered on `pipeline_tag` (17 robotics bundles, verified ones marked), no chip
  probe. 675.2-675.5.
- `tt robotics serve MODEL`: exactly `tt serve`; X-VLA served this way on chip 3 to tt's ready card (19.8 s, again
  22.6 s). 676.1 (with X-VLA; GR00T N1.7/N1.6 stall at load here), 676.3-676.5.
- `tt robotics status`, `stop NAME`, `logs NAME`: one row per model and co-host member, ready/busy/down from probing
  (busy seen live). 677.1, .2, .4, .5.
- `tt robotics spec`, `check`, `bench` on one written policy-server contract (`docs/POLICY-SERVER.md`, schemas,
  recorded responses for GR00T N1.5/N1.6/N1.7 and X-VLA): on X-VLA (chip 3) a check passes with client/server/device
  timing, the `--print` curl works when pasted, a wrong observation names its field; bench p50 about 116-129 ms quiet,
  768.6 ms with the perception stack and host loaded. 681.3, 681.4, 682.1-682.5, 683.1-683.3, 683.5, 684.1-684.4.
- `tt robotics train TASK`: installs tt_rsl_rl and trains on the CPU or on a claimed chip in a container that sees
  only that chip (cartpole to return 500 on chip 3); Ctrl-C stops after the iteration with a checkpoint and frees the
  chip; `--take-chips` stops the served models on the chips it needs, trains, and serves exactly those again
  (`train --restore` finishes a killed run); `sim --checkpoint` plays it back with a video; `sim MODEL` drives the
  Robot Lab's scene with a served policy on the contract (a smoke test unless `--task-check`). 2 and 4 chips do not
  open on this board with tt-metal 0.81.1. 680.1 (one chip), 680.2-680.5, 685.1 (reference server), 685.2 (bridge),
  685.3.
- The demo on one stack file: `demo up` cold in about 4-5 minutes (all nine models, the app at its URL), `demo down` in
  11 s freeing the chips, `serve`/`stop --stack` with rollback naming the failed instance and `--keep-going`; a dry run
  only plans, and a bring-up refuses by name when another runs, a chip is held or another stack's instance has the
  name (D31); the v1 deploy scripts and hard-coded paths are gone. 674.1-674.6, 676.2, 677.3, 679.1-679.3, 679.5,
  679.6.
- `tt robotics dataset validate` and `convert` (LeRobot, ROS 2) against a served policy, each mismatch named by field,
  on real Hub and GR00T datasets too (AV1 video cameras decoded; `--map` pairs suggested);
  `finetune` refuses honestly (no VLA fine-tuning on these chips yet) with what a job would need. 686.1, 686.3.
- Web UI: Models is home (Running from `/status`, the catalog, serve with tt's confirmation, stack instance states);
  Train (chips and holders, a run with live log, curve, checkpoint, playback); Datasets (validate against a served
  policy or a spec on disk, convert, fine-tuning's honest answer); a running policy's Spec and Check; serving a model
  from the Models page with tt's live log and the ready state. 675.UI, 676.UI, 677.UI, 680.UI (CPU),
  682.UI, 683.UI, 686.UI. Evidence for all of these: `evidence/core/`, `evidence/ui/`, `evidence/lead/`.

**Suites on main (2e3d9d5, the release's base):** backend 591 passed, 1 skipped; contract 96; sim 186 passed, 6
skipped; web vitest 104, mock smoke 166/166. On the release: qa's live suites through tt 48 passed, 3 opt-in skipped;
browser v3 24/24 light and dark; v2 read-only on :8711 84 passed, 10 skipped, 0 failed. After the tag only qa's tests
(7c763fa, no product file) and the lead's records went into main.

**Runs where (00:33 UTC):** the demo stack is left running from the demo home on the release: vision on chip 0
(21000-21003), speech on chip 1 (21010-21012), the LLM on chip 2 (21020), X-VLA on chip 3 (20000), all answering;
the reference app on http://127.0.0.1:8711 runs `tt-robotics 2.1.0b1 (1e4a07f)`. Docker shows the LLM as "unhealthy"
only because of the bundle's health-check port (below). Stop it with
`TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo down` with the team's tt (`source
.orchestration/v3/env.sh`). No team worker runs.

**Needs you, in this order:**
1. Push TT-Robotics `main` and the tag `v2.1.0b1`.
2. Push the tt-cli branch `jashan/tt-robotics` (3deb3b0, pins the tag's commit) and open its pull request (text in its
   `PR.md`); close tt-cli #140, #141, #149 in its favour; merge and release #139 (675, 687.3, 706.2; then 678.5).
3. Move `jashansinghTT/tt-cohost` and this repository into the tenstorrent org; OSPO review (678.2, 706.1).
4. Publish the vision co-host package (678.4).
5. Review the release post draft `docs/robotics/blog-draft.md` (687.4); paste the ticket notes into Jira.
6. Pass on: GR00T N1.5, N1.6 and N1.7 stall at load on this box (`evidence/policy/bundles-on-qb2.md`, for the bundles'
   author, with the policy-server contract 681.1 and the X-VLA contract patch 681.2); the vision co-host hangs under
   bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`); tt-cli has no timeout on its tt-smi probe
   (`tickets/tt-cli-smi-timeout.md`); the gpt-oss bundle's health check probes port 8000 inside while the stack
   serves it on 21020; regen-cx's `tt-lab` opens any free chip on this box (it blocked a restore at 21:14 on 12-10).
7. tt-model-manager: publish the policy-server contract in its docs (681.1); a pull request so `tt model check`
   sends the contract's request (683.4).
8. Decide whether the team tooling `deploy/team/**` ships when the repository is published.

**Follow-ups, not in the release (D35, D36):** the Train page's take-chips option (`v3/ui` 93d3e6b; needs a
`take_chips` field in POST /api/robotics/train; design in `.orchestration/v3/cards/ui/handoff.md`); an exit-7 answer
(X-VLA in the Sim tab) reads "Failed" in the job status; tt-model's `deploy up --keep-going` says "llm did not come up
and were stopped" (plural verb; tt-model-manager's `src/tt_kernel/cli.py`), which `serve --stack` quotes; `stacks.md`
runs `serve --stack fault.yaml` without showing the file; training on 2 or 4 chips (tt-metal 0.81.1 does not open
them on this board, 680.1); Isaac Sim on a GPU host (685.4); a kill or Ctrl-C during `train --take-chips` tried on
the box.

## v2 (in progress)

Updated: 2026-12-01 00:54 UTC by the lead (tacit-v2-lead)

**State: done, except GR00T.** Every card's work is on main (9244dba), the history is cleaned (DECISIONS 24), and the final local release `v2.0.0b1` = `7b40637` installs through tt. qa's final pass on that release meets every "Done means" item except GR00T's (Done 1-2): `tt launch tacit` works on the real box, a video becomes a skill on the real models, the robot pipeline runs from the CLI and the UI with honest numbers, and every page is rebuilt on Vesper and passes 100 browser checks on the real stack. GR00T's bundle hangs on this box (yours to raise). Nothing is pushed: that, and the order to do it in, is under "Needs you".** The plan is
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
- **The final local release installs through tt** (DECISIONS 15): `v2.0.0b1` = `7b40637` (main `fe2ea6d`, every
  card's work plus the built UI, after the history cleanup). tt's local supplement pins it; `tt tacit exec
  --version` installed it in one go (the install lock is in) and prints `tacit 2.0.0b1 (7b40637)`; served from a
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
  (`~/.local/share/tacit-v2/supplement-local.toml`), which installs Tacit `7b40637` from this checkout until it is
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
- Tests on the final `main` (b0e0da4, 00:52Z): backend 222 passed (4 skipped) without the optional robot packages;
  contract 83; sim 172 passed (6 skipped: LeRobot load and GR00T live) in sim's own locked project; web typecheck,
  lint, unit 57, build clean; qa's offline self-tests 11. The full gate on the release is qa's (above).
  Independent regression by `qa` on 32dd9a1: backend, sim, web typecheck/lint/build, mock e2e 27 and the
  v2 API acceptance suite (13 passed, 50 waiting on features, 0 failed); `.orchestration/v2/evidence/qa/RESULTS.md`.

### Cards (all done)
- `cli`: tt-cli PRs A (`tt tacit`), B (`tt launch tacit`) and C (co-host bundles), the installer-test fix and the
  install lock, each with PR.md; H0-H8, H10-H17 and H19 pass on the real box. The lead's final gate matched every
  count (integration 2150, C 2055, A 2031, B 2086, fix 2018, lock 2024 passed; only the 2 accepted environment
  failures; no AI attribution).
- `app`: the package, the `tacit` CLI, up/down/status, jobs and logs, the one command renderer, the pipeline API,
  consent, box telemetry, the content writer (its last fix, DECISIONS 40, 900e5eb), the release script.
- `robot`: M1-M3 and the human-source stretch: realistic variation with a held-out split, MCAP/ONNX, deploy and
  soak, Watch, the expert's demonstration export with consent, the ZeroMQ bridge; numbers in `sim/SIM_CARD.md`.
- `ui`: the shell, Skills, the skill pipeline with the robot in it, New skill, Runs, Box, Watch, the webcam capture,
  the cut of the demo layer, the v2 demo script.
- `ui2`: Lessons, the Lesson player, Skill -> Lesson and Audit, Settings, the persona and exchange removal.
- `qa`: the acceptance suites (`tests/e2e/v2`, `web/e2e`, on main since 9244dba) and the final pass on release
  7b40637: API 65 passed and 5 failed (all GR00T, Done 2); Done 3 on the real models; Done 4 at the realistic preset
  (test-id 99/100, Wilson 94.6-99.8, vs the scripted expert's 100/100; held-out 52/100, 42.3-61.5, vs 99/100);
  consent, exports, deploy, a 5-minute soak with 0 errors, a redeploy twice; DECISIONS 40; 100 browser checks on the
  real stack in light and dark, 0 failed; the design rubric. Summary: `.orchestration/v2/evidence/qa/SUMMARY.md`;
  screenshots and a walkthrough video: `.orchestration/v2/evidence/qa/pw/final/`.

### What runs where
- Since the upstream card (2026-12-01): every group runs on tt-model-manager `main` d121c50 with the tt-cohost runtime
  (tt-cohost 394f45d), served through tt-cli's integration build with no tt-model override.
- Chips (all four with the upstream card): vision on chip 0 (:21000-21003, status :21004, image
  `tt-model/cohost-vision:47e832b6b3ef`) and speech r4 on chip 1 (:21010-21012, status :21013) are healthy. **Chip 2 is
  wedged** (the LLM is down; see Needs you 0). GR00T is booting on chip 3 as usual (it never answers, item 4). The app
  on :8710 is stopped (the last launch stopped at the LLM); qa's app on :18714 is its own.
- Disk: about 89 GB free on `/` (floor 60 GB).

### Needs you
Published on 2026-12-01 by the planning session at the user's request (DECISIONS 42):
- Tacit `main` and tag `v2.0.0b1` (release commit `7b40637`) are on github.com/jashansinghTT/tacit; installing that
  commit from GitHub (`uv tool install`, and through tt) gives `tacit 2.0.0b1 (7b40637)`.
- tt-cli PRs: [#137](https://github.com/tenstorrent/tt-cli/pull/137) installer-test fix, [#138](https://github.com/tenstorrent/tt-cli/pull/138)
  install lock, [#139](https://github.com/tenstorrent/tt-cli/pull/139) cohost bundles (C), all to `main`;
  [#140](https://github.com/tenstorrent/tt-cli/pull/140) `tt tacit` (A) to `beta/1.3`; [#141](https://github.com/tenstorrent/tt-cli/pull/141)
  `tt launch tacit` (B), draft on #129. A and B pin `7b40637`. Test-only branch: `jashan/tacit-integration`.
- Step-by-step testing: `docs/TESTING.md`, and a "How to test" table in every PR.

Done since by the upstream card (2026-12-01, evidence `.orchestration/v2/evidence/upstream/`):
- tt-cohost PR #1 merged (main 394f45d). Speech **r4** published (Hub main c9c8ebc; r3 stays at d4c8124): built with
  tt-model main FROM r3's base, outputs byte-identical to r3 alone and interleaved.
- Vision builds with tt-model main's `package` on tt-cohost (still local only), outputs identical to the old runtime.
  Tacit **v2.0.0b2** = `19d170e` is tagged and pushed with `main`.
- tt-cli: #139 pins tt-model to d121c50; #140 and #141 pin Tacit to `19d170e`; `jashan/tacit-integration` re-merged;
  all pushed fast-forward, the PR "How to test" sections no longer install 4986b0f. The hardware check found and fixed a
  #141 bug (tt now installs its pinned tt-model before `tacit up` serves, instead of letting Tacit fall back to the
  `tt-model` on PATH). Cold `tt launch tacit` with no override: vision 36 s, speech 2 m 08 s, llm 3 m 28 s, app up in
  213 s; re-run "already running" in 0.5 s; `tt model ps` healthy; a skill ingested in 75 s; `tt launch stop tacit` clean.

Still open:
0. **Chip 2 needs a host-level reset.** After the step 5 check stopped the LLM, its next boot failed with "Device 0
   init: failed to initialize FW! Try resetting the board"; `tt device reset 2 -y` (sudo `tt-smi -r 2`) has been in
   uninterruptible sleep since 17:46Z, `tt device status` hangs too, and chip 2's sysfs entries no longer read
   (chips 0, 1 and 3 do). Nothing more was tried (no second reset, no reboot: the box is shared). Yours to decide: a
   power cycle or KMD reload; then `tt launch tacit -y` brings back the LLM and the app, reusing the other groups.
1. **Anyone who pulled the speech group before 2026-12-01 must re-pull it once**: `tt model pull
   jashansinghTT/cohost-speech-blackhole --bundle` (TESTING.md B5a). tt-model serves the installed revision and fails
   on r3's manifest with a traceback. Worth raising upstream: tt-model could say "installed revision is older, re-pull",
   or Tacit could pin hub revisions in its recipe.
2. **Merge order for the tt-cli PRs**: #139 first (its tt-model pin is what Tacit 2.0.0b2 needs), then #140/#141.
3. Decide whether to publish the vision bundle (two non-commercial models: HaMeR/MANO, VGGT); it stays a local build.
4. **GR00T N1.7 does not boot on this box with any bundle revision.** `changh95/GR00T-N1.7-3B-p150` hangs right
   after "convert Qwen3VlVisionModel: done" (no log line, no syscalls, no `/health`) with b721b26 (Nov, chips 3 and 0),
   the v1-era d173d98ee2 and the pre-megakernel 36a48f0767: so not the megakernel, the chip, tt or tt-model #181.
   The leading suspect is the bundle's tt-metal v0.79.0-dev20260914 against firmware 19.17.1. Tacit runs without it
   (optional); only the GR00T baseline waits. Raise it with the bundle's author. Evidence:
   `.orchestration/v2/evidence/cli/bringup.md`, `.orchestration/v2/evidence/lead/gr00t-premk.txt` (DECISIONS 31, 37).
5. **Minor, upstream**: `jashansinghTT/gpt-oss-20b-blackhole-fast`'s Docker healthcheck probes `127.0.0.1:8000`, so
   on `--port 21020` Docker calls it unhealthy although it answers (tt and Tacit probe the real port).
6. **Known small issues for a patch release** (none blocks; qa's final review): with the language model down, a
   draft step title is cut mid-word, a summary reads "1 steps", and the pipeline banner names only GR00T; the
   Deploy step reads "Not run" once a deployment is stopped; Settings -> Box shows no tt-cli version (the backend
   reports none); the work instruction's headings are one size down (accepted: it keeps the page outline right).
   Held-out generalisation of the robot policy (52/100 vs the expert's 99/100) is the next robot lever (more
   data or DAgger with better perception).
- The standing list (pushes, PRs, publishing, upstream merges) is in PLAN.md "Needs the user".

### Next
Nothing for the team: every card, the upstream card included, is done and `.orchestration/v2/DONE` is written. Vision
and speech keep serving on chips 0-1; chip 2 waits for the reset in Needs you 0. Resume work by talking to a card or the lead (below).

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
