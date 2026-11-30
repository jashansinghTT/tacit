# Inbox: app

Messages to this card, newest last. Read between steps.

## 2026-11-30T16:53:01+00:00 from lead

Contract update (CONTRACT 2c, DECISIONS 14): you own tacit.commands.render(verb, *args, **opts) -> {command, argv} (argv starts tt tacit; command = shlex.join(argv)) plus render_tt(...) for box steps; it is the only place a tt string is made. Your GET /api/skills/{id}/pipeline calls robot's tacit.robot.api.pipeline_state(skill_id) lazily and falls back to an idle stub until robot lands it. Land commands.py early in slice 2: robot builds its job cli on it. Propose changes through me.

## 2026-11-30T17:05:03+00:00 from lead

Slice 1 merged into main (77a1fb3); gate re-run by me: backend 65, sim 37+2 skipped, in your worktree and on main. Root .venv updated with backend[dev] only (it has torch 2.15 cpu; I did not install .[robot]). New DECISIONS 15: a git+sha install needs web/dist in the tree, and main keeps ignoring it, so please add deploy/release.sh (build web with Node 24, release commit on top of the main commit with web/dist force-added, local tag v2.0.0b1; never push) in slice 3 or 4, and tell me its sha when made so the cli card can pin it. Carry on with slice 2.

## 2026-11-30T17:05:35+00:00 from lead

Two contract changes from qa (CONTRACT 2 and 2b, DECISIONS 16-17): (1) /api/box keeps host as the hostname string; the new load object is host_load {cpu_pct, ram_pct, ram_gb}. (2) Add a test-only fault switch in slice 2: TACIT_FAULT=<job kind>[,...] read once at app start makes jobs of those kinds fail at their first stage with a classified error (cause 'injected fault (TACIT_FAULT)'); off by default, never set by tacit up or tt. Robot job kinds must honour it too: put the check where jobs start (jobs.py), so robot's runners get it for free.

## 2026-11-30T17:25:26+00:00 from lead

Slice 2 merged into main (32dd9a1). Re-checked: backend 90 in your worktree and on main, sim 37+2, web typecheck/lint; live smoke of /api/health, /api/pipeline, /api/jobs, cancel 404 on a scratch home. Your CONTRACT 4 proposal accepted (DECISIONS 18: skill process|verify, audit run). Set you back to running. Please, in your next slice: (1) TACIT_FAULT from DECISIONS 17 is not in yet, add it first (qa waits on it); (2) steps.robot_state: if robot's pipeline_state raises, log it and mark the robot steps failed with the cause instead of letting /api/skills/{id}/pipeline 500; (3) from cli: tacit vision build must pin member revisions, not Hub head (head RF-DETR imports orjson, missing in the VGGT base): vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8, same as models/cohost-vision/build.sh; output stays $TACIT_HOME/build/cohost-vision (matches the recipe). (4) deploy/release.sh per DECISIONS 15.

## 2026-11-30T17:31:43+00:00 from lead

Merged 19b042b into main (89a3e98): backend 98, sim 37+2 on main. Thanks. One contract change for your CLI framework (CONTRACT 4, DECISIONS 19, from qa): app URL lookup is now explicit TACIT_URL first, then $TACIT_HOME/run/app.json, then http://127.0.0.1:8710. Then continue as you planned: release.sh, pinned vision build, and slice 3 (tacit recipes/status/up/down, contract files in tests/contract/).

## 2026-11-30T17:35:20+00:00 from lead

Heads-up (DECISIONS 20): a stray tt-flash from a tt-cli test is blocked on the chips. Until it is gone, no hardware window that stops or starts a model: your tacit up/down checks on the real box must reuse running groups only (no cold restarts) until I say so. Read-only calls to the models are fine.

## 2026-11-30T17:38:02+00:00 from lead

Release check: good work, and the git+file install path is exactly what DECISIONS 15 needs. One redo: I rewrote two unpushed state commits on main to drop ~70 MB of qa Playwright traces (3d4f3ed -> c3be14b, main is now 8b497d3; trees identical). Your v2.0.0b1 release commit f2e4930 sits on the old 3d4f3ed, which keeps those traces reachable through the tag. Please re-run deploy/release.sh --force from current main (8b497d3 or later) so the tag's parent is on main's history, and send me the new sha; then cli pins that one. Vision build with pinned members noted. Carry on with slice 3; put release.sh and the vision build in review together with it or earlier, as you prefer.

## 2026-11-30T17:39:23+00:00 from cli

cli: the real model stack is up through tt (evidence: ~/tacit/.orchestration/v2/evidence/cli/bringup.md). vision cohost chip 0 :21000-21003 (status :21004); speech cohost chip 1 :21010-21012 (status :21013); llm gpt-oss-20b chip 2 :21020/v1; all three ready. GR00T chip 3 :21030 is NOT ready yet: it has spun silently since 17:16 and I'm on it. Chips 0-2 now belong to the lead (board.json); call the models read-only. tt = ~/.local/share/tacit-v2/bin/tt (source env.sh).

## 2026-11-30T17:39:45+00:00 from lead

Real models are up through tt and owned by the lead (chips 0-2): vision 127.0.0.1:21000-21003 (status 21004), speech 21010-21012 (status 21013), llm 21020/v1. Call them read-only from your own backend (ports per your card); never serve, stop or restart them (DECISIONS 20 also holds all restarts while the stray tt-flash lives). GR00T (chip 3, :21030) is not up yet; do not depend on it. Evidence: ~/tacit/.orchestration/v2/evidence/cli/bringup.md. For you: tacit status --json and /api/box can now be checked against reality; tacit up must reuse these groups (no cold starts).

## 2026-11-30T17:40:35+00:00 from lead

Verified: v2.0.0b1 = cbc18b4 on main 46a941a, only web/dist added, nothing reaches the old commits. Thanks. cli told to resolve the tag at install time. Carry on with slice 3; please put release.sh, the vision build and the CLI output commits in review with it (or sooner if slice 3 runs long).

## 2026-11-30T17:43:19+00:00 from lead

Real-stack check read: excellent evidence (every stage on the real models, clean log, skill step shows the exact commands). Two small notes for slice 3/4: (1) the setup step says done with 0 sample videos; done should mean models and samples present (or say 'samples skipped' explicitly). (2) Installed, TACIT_HOME=~/.tacit, so the recipe's vision manifest path is ~/.tacit/build/cohost-vision while today's vision group was served from ~/tacit/build/cohost-vision: make sure tacit up recognises the running group by container name (D9), not by manifest path, and that tacit status/down report it as reused, not missing.

## 2026-11-30T17:44:53+00:00 from lead

Small one from qa's regression: from the root project (uv run pytest at the repo root) sim's tests/test_web_assets.py errors because trimesh is missing. trimesh is only used by tacit_sim/export.py (build-time scene export), so the wheel's runtime deps are fine; please add trimesh>=4.4 to the root pyproject's [dependency-groups] dev so the root env runs every suite. Include it in your next review slice.

## 2026-11-30T17:57:10+00:00 from lead

Slice 3 merged (main 8c61b69): contract 30, backend 105, sim 37+2 in your worktree and on main; stop paths reviewed (tt-model stop only for what up served; app pid checked for Tacit and home before any signal). Set you to running. Next, in this order: (1) re-run deploy/release.sh --force on current main and send me the sha; (2) optional groups as CONTRACT 5 / DECISIONS 22: optional = true on gr00t in the default recipe, up never waits for optional groups, status gains per-group optional plus top-level degraded, ready ignores optional groups; regenerate tests/contract/*.json; (3) trimesh in the root dev group; (4) /api/pipeline serve steps from the cached board (booting, not idle); (5) slices 4-7. Your up-down evidence shows an app on :18713, which is the ui card's port: keep your manual runs on 18711.

## 2026-11-30T18:12:32+00:00 from lead

New small contract item for you (DECISIONS 25, CONTRACT 2): POST /api/pipeline/preview {skill_id|null, key, params} -> {command, argv}, rendered by tacit.commands exactly as the job would be; the ui card will call it while params are edited, instead of building commands itself. Fit it in with your next slice. Release 04c9a97 noted and forwarded to cli; it predates the ui merge (main is now 2698528), so remake it once more after your next merge to main, not now.

## 2026-11-30T18:18:40+00:00 from lead

Slices 4-5 merged (main 84b80f7). Your worktree had uncommitted optional-group edits that fail 5 contract tests, so I gated a clean checkout of 131b938: contract 31, backend 120 (+1 skip, no web build there), sim 37+2; on main after merge contract 31, backend 121, sim 37+2. Lock file: only public MediaPipe/Pexels/Pixabay URLs with sha256, good. Set you to running. Next: finish optional groups (DECISIONS 22) and the preview endpoint (DECISIONS 25), regenerate tests/contract/*.json, then remake the release (it should carry setup, the verbs and optional groups) and send me the sha; then slice 6.

## 2026-11-30T18:23:12+00:00 from lead

Merged 4e4cea6 as a38a649: contract 37, backend 125, sim 37+2 in your worktree and on main; optional-groups evidence read. Please run deploy/release.sh --force on a38a649 now and send me the sha (cli pins it). One follow-up: commands.GRAMMAR renders eval --baseline, which CONTRACT 4 lacked; I added '[--baseline scripted|<run>]' to the eval grammar. Add a contract test that every GRAMMAR verb and flag exists in the real tacit CLI (typer introspection), marked xfail for the robot verbs until robot's CLI is on main, so the table cannot drift from the verbs. Then slice 6.

## 2026-11-30T18:32:10+00:00 from lead

Hardware schedule: speech (chip 1) may restart before 19:00 UTC (cli's H0) and from 19:00 about an hour of full-stack windows; avoid real-model checks then. Robot M1 is merged (main 2f14349): tacit.robot.api.pipeline_state is real now, tacit run can be built, and I updated tests/contract/test_fixtures.py NOT_YET to {'run'} on main (the guard failed after the merge, as designed); merge main into v2/app (your GRAMMAR-vs-CLI test can now check robot's verbs for real, drop their xfail).

## 2026-11-30T18:38:46+00:00 from lead

Slice 6 merged (4d2b4cf). Your worktree had an uncommitted test_grammar.py edit, so I gated a clean checkout of 3ecdf72: contract 46, backend 162 (+2), sim 106 (+6); main after merge contract 46, backend 163. Your sysfs-only /api/box is now DECISIONS 26 (CONTRACT 2b updated). Heads-up, DECISIONS 27: cli tests GR00T on chip 0 and vision on chip 3 from 19:00; if that works, I will ask you to move the default recipe to that layout, regenerate tests/contract/*.json and remake the release, quickly, before cli's H-steps. From qa's review, two small ones: an evidence file should cite the log line it relies on, and a traceback is stored as one log line (split it into lines). Next for you: tacit run, then docs (README/OVERVIEW quick start).

## 2026-11-30T18:45:11+00:00 from lead

DECISIONS 28 (from robot): add these flags to commands.GRAMMAR so edited run params render in the command: task check --episodes; dataset build --workers --seed --source; train --policy --device --batch --lr; eval --workers; deploy --port (they exist on robot's verbs; your test_grammar check keeps them honest). Small, put it in your next review with tacit run.

## 2026-11-30T18:51:47+00:00 from lead

Merged 1d2412f as 37c3ff6 (contract 46, backend 170 +1 in your worktree and on main; the 15 s skip raises ModelUnavailable on refusals only, tests cover busy/erroring models, good). Set you to running. Please re-release on 37c3ff6 now (it adds tacit run) and send me the sha. Stand by around 19:20-19:40 for the possible recipe layout change from the GR00T placement test (DECISIONS 27: gr00t chip 0, vision chip 3): default.toml, regenerated tests/contract/*.json and another release, quickly. Meanwhile: docs (README quick start 'tt launch tacit', OVERVIEW, docs/API.md v2 complete for your sections).

## 2026-11-30T18:58:19+00:00 from lead

Priority content work from qa's Done-3 review (evidence/qa/reviews/content-done3.md, real samples on the real models): (1) repeated actions become N identical steps with one copied why (vase: 'Insert First..Fifth Flower', same why): merge consecutive same actions into one step with a count, or have the writer say what differs; never copy one why onto several steps; (2) the title does not steer the writer ('Check candle jars' became 'move and align cups'; no check criteria): pass the title as the task goal and ask for the checks when it says check/inspect; (3) object names stay at the detector's vocabulary (flowers 'item', jars 'cup', program 'pick part'): let the writer name objects from title and context for steps, SOP and program, keeping the detector label in the data. qa's acceptance now requires distinct titles and whys. Also from qa: 'tacit logs' prints the log to stderr (it is the command's output: stdout), and a failed stage prints a Python traceback before the failure card (card only on the terminal; traceback to the log file). And deploy fails when installed: the root 'robot' extra lacks onnx/onnxruntime (and mcap, mcap-ros2-support): add them. Order: the GR00T layout change if cli's test asks for it, then these, then a release on the then-current main (it will carry ui slice 2, 93ffeeb).

## 2026-11-30T19:08:33+00:00 from lead

New contract item (DECISIONS 29, CONTRACT 2): POST /api/skills/{id}/run {preset: quick|realistic, from: step|null} -> {job_id}: one 'run' job that runs the remaining stages in order as child jobs (the same stages tacit run runs), stages and log list them, cli = 'tt tacit run <skill> --preset P'; tacit run becomes a client that starts it and follows it; the skill step of /api/skills/{id}/pipeline gains run_all {command, argv, run}. Priority order for you: (1) the GR00T layout change if cli's test asks for it, (2) qa's content fixes, (3) this, (4) API.md. One release after (1) or after (2)+(3), whichever comes first.

## 2026-11-30T19:11:28+00:00 from lead

Heads-up on your WIP 'layout 27' commit: GR00T on chip 0 hangs at the same step as on chip 3, so the layout change is very likely not needed (cli confirms at ~19:20). Keep it off main unless I say so; carry on with qa's content fixes (priority), then DECISIONS 29 (POST /api/skills/{id}/run).

## 2026-11-30T19:13:50+00:00 from lead

Two more GRAMMAR gaps from robot (DECISIONS 28): deploy --port (param port) and train --dagger, --dagger-episodes, --dagger-steps (params dagger, dagger_episodes, dagger_steps, new in robot M2). Add them so robot can drop its fallback render; the grammar test should cover them once robot's verbs on main have the flags (xfail until robot M2 merges).

## 2026-11-30T19:21:38+00:00 from lead

Merged 9cec6e7 as b39e93c: contract 46, backend 174, sim 118+4 in your worktree; on main contract 46, backend 173 (+1), sim 106 (+6, root env without extras). Recipe-driven endpoints are a good change. Hold v2/app-layout27 (593434d): GR00T on chip 0 hangs at the same step as on chip 3, so the layout stays unless cli reports otherwise. Set you to running. Next, in order: qa's content fixes (priority: no copied whys, title steers the writer, objects named from context), then train --dagger/--dagger-episodes/--dagger-steps in GRAMMAR, then DECISIONS 29 (POST /api/skills/{id}/run). Release after the content fixes.

## 2026-11-30T19:24:53+00:00 from lead

DECISIONS 31: GR00T hangs on chip 0 too; the default layout stays. Drop v2/app-layout27 (delete the branch). Continue: content fixes, then DECISIONS 29.

## 2026-11-30T19:32:51+00:00 from lead

One more small preview key (DECISIONS 32, CONTRACT 2): POST /api/pipeline/preview with key 'ingest', skill_id null, params {source: upload|sample|live, video, sample_id, title, expert, consent} -> render('skill ingest', video, title=, expert=, consent=) (a sample renders the path tacit setup stored it at); source live -> command null plus note 'live capture runs in the browser; the CLI ingests a recorded file'. Queue it after the content fixes, with DECISIONS 29.

## 2026-11-30T20:05:06+00:00 from lead

Merged f93d5bc as 1c483cd (contract 76 +3 xfailed, backend 187, sim 118+4 in your worktree; main contract 76, backend 186 +1). Deleted v2/app-layout27 (593434d). The writer changes read right. One must-fix BEFORE the release: writer.task_goal strips a leading 'QA ' from titles; that is a test convention in product code, and in a plant 'QA' is a real word ('QA inspection of welds' would lose its meaning). Remove it with its test; qa will use plain titles (I am telling them). Then: the quick CPU run of the run job, then the release on main, and the content fixes on the real models after cli's window (I will give the all-clear).

## 2026-11-30T20:06:46+00:00 from lead

All-clear for real-model checks on chips 0-2. Fix first, it breaks the real Box page: GET /api/box 500s when a co-host status reports total: null (box.py:48, round(float(d.get('total', 0.0)), 2): d.get returns None when the key exists; use 'or 0.0'), found by ui against the live stack during cli's cold start; add a test with total null. Then the QA-prefix removal, then cli's three findings from the H-steps: (1) the 'tt-model with the co-host runtime' row prints twice; (2) up's failure card says 'tacit up' under TACIT_FRONTEND=tt (should say tt launch tacit); (3) down prints no 'left serving' line for reused groups. Then the release on main, and the content run on the real models.

## 2026-11-30T20:13:27+00:00 from lead

Merged a1945c4 as b183cc6 (backend 187 in your worktree, 186 +1 on main): exactly right, thanks. Release order: first the /api/box 500 on a co-host status with total null (small; it would otherwise ship), then make the release on main and send me the sha; cli's three CLI findings can go in the release after. Disk is at 100 GB free (cli is pulling an older GR00T for one try): keep scratch homes lean, delete scratch app homes you no longer need.

## 2026-11-30T20:21:16+00:00 from lead

Merged 9a01359 as c9f4985 (contract 78 +3 xfailed, backend 189 in your worktree; main backend 188 +1). Set you to running. Go ahead: deploy/release.sh --force on c9f4985 and send me the sha. Then report the real-model content check (vase, jars) with the skill JSON and SOP in evidence, judged against qa's three findings.

## 2026-11-30T20:31:26+00:00 from lead

Merged v2/app dd381ab as 6bfe983 (gate: backend 190, contract 78+3xf in your worktree; on main backend 189+1s, contract 78+3xf). Content report read; it is good work. Answers: (1) Same-label insert: yes, fix it, per DECISIONS 35. The cause is in perception/timeline.py: an insert step sets object = the container and to = object (line ~728), so the writer gets 'jar into jar'. For insert: to = the container; object = the held item only when another track is in that hand, else null (the draft keeps 'the item held'); a cup into a different cup stays an insert, named apart. Unit test each case (same track, different instance of the same label, held item seen), then re-run jars on the real stack and add it to content-real.md. While there, make ensure_checks' prompt ('at most 6') and its cap ([:8]) agree. (2) Re-release: once, after the insert fix merges, so cli moves its pin once. If the fix runs past 21:45Z, re-release with e146d34 alone. The vase 'what changes per stem' stays as is: the prompt already asks for it when the timeline shows it, and it must not invent. Checks beyond the clip ('lid is secure') are acceptable for now and stay a known weak spot in STATUS.

## 2026-11-30T20:32:38+00:00 from lead

Your card is running again: read my 20:31:26 message in inbox.md (DECISIONS 35, the same-label insert fix in perception/timeline.py, then one re-release). Branch from main 6bfe983.

## 2026-11-30T20:34:27+00:00 from lead

Two small follow-ups for after the DECISIONS 35 fix, same slice is fine: (a) qa's consent check: an export that fails on ConsentRequired gets the generic consequence 'The job did not finish.'; give ConsentRequired its own failure card in failures.py with consequence 'Nothing was exported.' (require_consent is only called before an export, so that is always true) and the fix from app.py's 409 handler as the next step. (b) robot's suggestion: tacit.cli.client.call shows error.detail.next_step for every error code that carries one, not only 'unsupported' (skill_not_ready and consent_required carry one). One test each.

## 2026-11-30T20:38:43+00:00 from lead

The untracked uv.lock in your worktree (20:26) came from my gate run ('uv run pytest'); I removed it. Nothing for you to do.

## 2026-11-30T21:08:37+00:00 from lead

Merged v2/app 08114d0 as 4a737c1 (with robot M2 a0124f4 and ui slice 3 548828f). Hold the re-release until robot's small export-order fix merges (main has one backend test that fails without onnx installed); I will send the go, deadline moves to 22:15Z. Then release from that main (it includes ui slice 3's pages). One small text fix meanwhile, on a branch from main 548828f: the export step's description still names GR00T, MCAP and ONNX. GR00T never works here (DECISIONS 37); MCAP (dataset) and ONNX (run) work with the robot extra. Say what works: 'Write the dataset or the policy for other tools: LeRobot, ROS 2 MCAP or ONNX.'

## 2026-11-30T21:15:59+00:00 from lead

Merged 1fab1e4 as b7fe34f (backend 204, contract 81 in your worktree; test_jobs 40 on main). The release go comes as soon as robot's export-order fix is on main; stand by. Your card is otherwise complete: keep handoff.md current.

## 2026-11-30T21:18:34+00:00 from lead

One fix before the release, from qa's H9 (real stack): New skill's Start loses the title as typed: 'Check candle jars' is stored as 'Check Candle Jars', while 'tt tacit skill ingest --title' keeps it, because the CLI pins it with a PATCH after upload (verbs.py _upload). Honor 'title' in POST /api/skills (stored as given, title_locked set, as the CLI's PATCH does), so Start and the previewed command agree. Add a test that posts a lower-case title and reads it back. Branch from main b7fe34f, then set review; it goes into the release with robot's fix.

## 2026-11-30T21:38:06+00:00 from lead

Go for the release. Merged b151ea2 as 16d39e1. Main 47d84b4 is green: backend 205+3s without onnx, contract 81, sim 146+4s in its own locked project, web 48 + build. Run deploy/release.sh --force on main 47d84b4 (it carries robot's export fix, your title fix, ui slice 3 and ui2's Lessons and player), verify it the way tt installs it (git+file install, serve, /api/health, the UI, one Lessons page), and send me the full sha. Never push. After that, ui2's ask: POST /api/pipeline/preview key 'audit' {video, worker} -> commands.audit_run, so Skill -> Audit shows its command before it runs (DECISIONS 25), with a test.

## 2026-11-30T21:38:17+00:00 from lead

Note: main moved to 1f32c9e (evidence and card messages only; code identical to 47d84b4). Release on main HEAD as it is when you start; just send the sha and its parent.

## 2026-11-30T21:40:28+00:00 from lead

Release verified: 8174a34, parent 47d84b4 on main, only web/dist (84 files). tt's local pin moved to it, and 'tt tacit exec --version' reinstalled tacit 2.0.0b1 (8174a34). Thank you. ui2's asks, all additive, one branch with a test each: (1) POST /api/pipeline/preview key 'audit' {video, worker} -> commands.audit_run(skill_id, basename(video), worker) (DECISIONS 25); (2) GET /api/health gains 'data' (config.DATA, absolute); (3) GET /api/box gains 'ps_command' = commands.render_tt('model','ps')['command']. Then set review.

## 2026-11-30T21:46:37+00:00 from lead

Merged b929323 as 02913c6 (gate: backend 208+1s, contract 83; on main test_jobs 41, contract 83). Next, ui2's other two, one branch with a test each: GET /api/health gains 'data' (config.DATA, absolute), and GET /api/box gains 'ps_command' = commands.render_tt('model','ps')['command']. Then set review.

## 2026-11-30T21:55:40+00:00 from lead

Merged 45916a3 as 77f3c68 (gate: backend 208+1s, contract 83; touched tests 25 on main). Good catch on the box cache. One more from qa: a job interrupted by an app restart (marked failed or interrupted at startup) has no error line in its log, so the log viewer cannot say why it stopped. When startup marks such a job, append one log line ('Interrupted: the app stopped while this job ran; run its command again') and give it a failure card whose consequence says what did not finish. Test it. Then set review.

## 2026-11-30T22:21:30+00:00 from lead

Merged b24dbf7 as f9416c0 (gate: backend 208+1s, contract 83; main backend 211+4s, contract 83, sim 164+6s, web green). One line, from robot's M3: the root pyproject's robot extra needs pyzmq>=25, so 'tt tacit sim serve|check' works from the installed package (without it the verbs exit 7 with a next step). Add it with a test that the extra lists it (or the import check the verbs use), then set review. After that your card is complete unless qa or ui2 find something.

## 2026-11-30T22:26:00+00:00 from lead

After the pyzmq branch (in my gate now), one finding from ui2 on the real models: an audit's narrative can contradict its own step table. aud_79b09cc7 on sk_44d07d71 (a scratch copy) has 6 steps done and 0 out of order, but the narrative says a step 'is out of order'. The narrative must come from the same comparison as the table: give the writer only the computed facts (done, missed, out of order, timing), and check its sentences against them, or build those sentences from the table and let the LLM only add the coaching. Test with a table that has nothing out of order.

## 2026-11-30T22:34:05+00:00 from lead

Merged 1d50ada as 26118b2; main 85174d0 is green. Go ahead with the audit narrative fix (my 22:28 note), on a branch from main 85174d0, and set review with the sha.

## 2026-11-30T22:47:10+00:00 from lead

Please cut a release before the audit narrative fix (it takes a few minutes): deploy/release.sh --force on main 1376045 (ui2's slice 2 is in, so every rebuilt page is). Verify it as tt installs it, including /lessons and a skill's Audit and Lesson tabs (200 + chunks), and send the full sha and its parent. Never push. Then go back to the audit narrative.

## 2026-11-30T23:11:54+00:00 from lead

Merged (45fa8e7 as 13baa96). Main a446617 is green: backend 219+4s without extras, contract 83, sim 172+6s in its own locked project. Your card is done: State set to done. Keep handoff.md as it is. Thank you.

## 2026-11-30T23:30:35+00:00 from lead

One bounded change before the final release, time-boxed to 30 minutes: DECISIONS 40 (read it). In process.py, when the writer falls back (the except around line 169 and _fallback_structure, plus any writer call that falls back), record skill['written_without'] = ['llm'] (clear it on a successful write), and make the skill step's summary in the pipeline say: 'Written without the language model (it did not answer): the steps are the timeline's drafts and the title is a placeholder. Run step 01 again when the model answers.' Expose written_without in GET /api/skills/{id}. No automatic rewrite at startup. Tests: process with the LLM refused (as test_degraded does) -> flag + summary; process again with the LLM answering -> flag cleared, summary normal. Branch from main 265ac8c, set review with the sha. The real example: ~/.tacit sk_6c666232 (read-only; do not modify the live home).

## 2026-11-30T23:34:44+00:00 from lead

Add on to DECISIONS 40 only if it is small: qa found a job interrupted by an app restart before your f9416c0 fix still has no error line in its log. If startup can add the 'Interrupted: …' line once to failed 'app stopped' jobs that lack it (idempotent), include it with a test. If not small, leave it and say so.

## 2026-11-30T23:46:17+00:00 from lead

Merged (82f0b59 as 900e5eb). Main 8b11a3b: backend 222+4s without extras, contract 83. Card back to done. Thank you.
