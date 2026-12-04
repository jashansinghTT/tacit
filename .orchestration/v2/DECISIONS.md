# v2 decisions

Numbered, newest last. Each says what was decided and why. The lead appends; nobody rewrites an
old entry (supersede it with a new one instead).

1. **Shape of the integration: `tt launch tacit` plus `tt tacit …`.** `tt launch tacit` installs a
   pinned Tacit and runs `tacit up`, which serves the model groups and starts the app;
   `tt launch stop tacit` runs `tacit down`. `tt tacit <verb>` forwards to Tacit's own `tacit` CLI.
   Why: it is the shape tt-cli's maintainers already accepted for apps (`tt launch deep-research`,
   PR #129, where the app serves its own models) and for forwarded tools (`tt bio`, PRs #121-123).
   The UI and the CLI share one job system, so every UI step has a real command behind it.

2. **Three tt-cli branches, no new beta branch.** A `jashan/tacit-command` (`tt tacit`) on
   `beta/1.3`; B `jashan/launch-tacit` (`tt launch tacit`) stacked on `raahem/launch-deep-research`;
   C `jashan/cohost-bundles` (cohost-aware `tt serve`/`tt model ps`, manifest paths, catalog
   engine) on `main`. Why: PR #128 moved betas to one shared `beta/1.3`; B reuses #129's recipe
   machinery instead of duplicating it; C is a general `tt serve` fix, not a beta feature. A local
   integration branch merges all three for end-to-end tests. Nothing is pushed.

3. **tt-model for cohost: `feat/cohost-runtime` 4986b0f until #214 merges.** Installed into its own
   uv tool dir and passed as `TT_TOOL_BIN_TT_MODEL` / `TACIT_TT_MODEL`; the September `tt-model` on
   PATH is never used or replaced. Why: no tt-model-manager `main` commit supports `kind: cohost`
   yet; 4986b0f is tt-cli's current pin plus cohost only, serves the published speech bundle (r3)
   and Tacit's vision build unchanged. It is never written into `supplement.toml`.

4. **Tacit becomes one installable distribution.** A root `pyproject.toml` (distribution `tacit`,
   console script `tacit`, packages `backend/tacit` and `sim/tacit_sim`), recipes and the built web
   UI inside the wheel, torch pinned to the CPU wheel. Why: tt-cli installs uv tools from a git
   commit with no subdirectory support, and users must not need Node to install. `TACIT_HOME`
   defaults to the repo in a checkout (nothing changes for developers) and to `~/.tacit` when
   installed.

5. **`tt launch stop tacit` stops only what Tacit started.** Groups that were already serving and
   were reused are left running, with a note. Why: matches the "never serves over models it did not
   start" promise; stricter than #129 on purpose.

6. **Vision stays a local build; nothing is published.** `tacit up` builds the chip-0 vision group
   locally and serves it from its manifest path. Publishing it, republishing speech for #214, pushing
   Tacit or a tag, and opening PRs are the user's (STATUS "Needs you"). Why: two of its models are
   non-commercial (HaMeR/MANO, VGGT); uploads are outward-facing.

7. **Realistic robot pipeline, honest numbers.** Stages task, dataset, train, eval, export, deploy;
   `realistic` preset by default for the CLI (1,000 episodes, 20k steps x 3 seeds, noisy
   observations, 100 test episodes per split, in-distribution and held-out, Wilson 95% intervals,
   paired comparison with McNemar); `quick` preset for live demos, still with intervals.
   "Robot-ready" means the lower bound of the test-id interval is at least 80%. Why: 20 trials
   cannot tell an 85% policy from a perfect one (20/20 has a 95% interval of 84-100%), and the old
   validation leaked frames between train and validation.

8. **No GPU here, so Isaac and VLA fine-tuning are honest hooks.** Physics stays on the CPU
   (MuJoCo); policies run on CPU or the TT-served GR00T; a ZeroMQ environment bridge and Isaac
   scripts follow the established "simulation on a GPU host, learning and inference on Tenstorrent"
   pattern and are labelled "not run: no GPU". VLA fine-tuning exports GR00T-format data and prints
   the exact command for a GPU host. Training on a TT chip is an experiment for later, never claimed
   without a measured table.

9. **Simple UI: TT Studio's Vesper design, Open WebUI's layout.** Use `@tenstorrent/vesper` 0.5.3
   (MIT) and move the web app to React 19.3. Routes drop from 16 to 7 (Skills, New skill, Skill with
   Pipeline/Lesson/Audit tabs, Lessons, Lesson, Runs, Box; Settings as a modal). Cut: landing page,
   personas, tour, Skill Exchange (browse, sell, library, earnings), Reflex glove, intro music, the
   real-vs-AI showcase and the 3D chip map. Kept and moved: consent (a field at capture, required by
   export), verification (a row in processing), lessons and the voice tutor. Why: the product is for
   daily factory use, it should feel like a sibling of TT Studio, and everything cut was demo layer.

10. **Every pipeline step is a CLI step panel.** The panel shows the exact `tt …` command the backend
    renders (the UI never builds command strings), a copy button that also works over plain HTTP, Run
    and Cancel, a tt-cli-style checklist, a live log and a tt-cli-style failure card. Why: the user
    asked for the CLI features to be visible step by step, and one renderer keeps UI and CLI honest.

11. **Team mechanics: tmux plus headless Claude workers, the dmux pattern without dmux.** One branch
    and worktree per worker, a supervisor that resumes stalled workers, a lead that is the only
    integrator. ECC skills are reference material in `.tools/ref/ecc`. Why: it must keep running when
    the user's laptop disconnects; dmux is an interactive pane manager and adds nothing unattended.

12. **Shared orchestration state lives in the main checkout only.** Workers write their
    `status.md`, `handoff.md`, inbox replies and evidence to `~/tacit/.orchestration/v2/…` by
    absolute path, never in their worktree copy, and never commit `.orchestration/` in their
    branches. The lead commits orchestration state on `main`. Why: one source of truth, no merge
    conflicts on status files.

13. **Research notes stay out of git.** `.orchestration/v2/research/` is gitignored. Why: the
    repository is public and the notes paraphrase internal sources.

14. **Two named Python seams between `app` and `robot` (CONTRACT 2c).** `tacit.commands.render(verb,
    *args, **opts)` (app) is the only place a `tt tacit …` string is made; `tacit.robot.api.pipeline_state
    (skill_id)` (robot) reports each robot step's status, job, summary, CLI arguments and run call, and
    the app turns that into pipeline steps. Why: the app's pipeline endpoint needs robot state and the
    robot's jobs need rendered commands; naming both signatures now lets each card stub the other and
    build in parallel instead of waiting a round trip through the lead. Either card may propose a change
    through the lead.

15. **The built web UI reaches a git install through release commits, not through `main`.** `main`
    keeps ignoring `web/dist`. A release script (`deploy/release.sh`, app card) builds the UI with
    Node 24, makes a release commit on top of the `main` commit it builds from that force-adds
    `web/dist`, and tags it (`v2.0.0b1`, …); tt-cli pins that tag's commit sha. The local integration
    runs (`repo = "file:///home/jashan/tacit"`) pin a local release commit the same way; pushing the tag
    is the user's. Why: tt installs Tacit with `uv tool install git+…@sha`, which builds the wheel from
    the git tree, and the wheel's build hook rightly refuses to build without the UI (DECISIONS 4: no
    Node at install). Tracking `web/dist` on `main` would make every UI change a large generated diff
    and a merge conflict between cards.

16. **`/api/box` keeps `host` as the hostname; host load is a new `host_load` object.** CONTRACT 2b
    named the new `{cpu_pct, ram_pct, ram_gb}` object `host`, but v1 already returns `host` as the
    hostname string and the web Box page shows it. Why: an additive field breaks no client during the
    weeks when the old and new UI coexist on `main`; reusing the name would show `[object Object]`
    until the `ui` card's Box lands. Raised by `qa`.

17. **A test-only fault switch, `TACIT_FAULT=<job kind>[,…]`, read at app start.** Jobs of those kinds
    fail at their first stage with a classified error. Why: the failure card (CONTRACT 2 `error`,
    DECISIONS 10) is a "Done means" item and must be checked end to end in the API and the browser,
    and no real job can be made to fail deterministically without breaking something real. It is off
    unless set when the app starts, and neither `tacit up` nor tt ever sets it. Raised by `qa`.

18. **Three more verbs in the CONTRACT 4 grammar: `skill process`, `skill verify`, `audit run`.** The
    app's existing jobs (process a skill, the 3D check, a worker audit) now carry these commands in
    `job.cli`, so they must be real verbs. Why: every job shows the command that does the same thing
    (DECISIONS 10); a job whose command does not exist would break that promise. They sit under the
    `skill` and `audit` top-level names tt already forwards, so tt-cli needs no change. Proposed by `app`.

19. **An explicit `TACIT_URL` wins over `app.json` for the CLI's pipeline verbs.** Lookup order: the
    `TACIT_URL` environment variable when set, else `$TACIT_HOME/run/app.json`, else
    `http://127.0.0.1:8710`. Why: a setting the user typed must not be silently overridden by a file the
    app wrote; with the old order `TACIT_URL=…:18714 tacit jobs` talked to :8710 whenever an app was
    running from the same home. tt never sets `TACIT_URL`, so `tt tacit …` still finds the app through
    `app.json`. Raised by `qa`.

20. **On this box tt-cli's suite always runs with `-k 'not refreshes_a_stale_cache_once'`, and no model
    is stopped or restarted while a stray `tt-flash` is alive.** `tests/cli/test_self_update_cmd.py::
    test_update_refreshes_a_stale_cache_once` (on tt-cli `main` too) runs the real `tt update --yes`,
    which runs tt-installer with firmware update on. Three earlier runs found ROM 19.17.1 newer than the
    bundle's 19.15.0 and wrote nothing; the 17:25 run's `tt-flash flash fw_pack-19.15.0.fwbundle` (no
    `--force`) is blocked in the driver's `tt_cdev_open` on chips the served models hold, and has
    written nothing. It is left alone: another session asked that it not be killed, and a signal to a
    process in that state only lands when the open returns. Hardware windows that stop or start a
    model (H0, `tacit up`/`down` cold restarts) wait until `pgrep -f tt-flash` is empty. Why: a firmware
    tool must never get a chip in the gap between one model stopping and the next starting. Gate counts
    for the cli card are reported with that one test deselected. Found by the `cli` card.

21. **Evidence in git is what a reader needs, not what a test runner leaves behind.** Playwright
    `test-results/`, `.playwright-artifacts-*/` and traces under `.orchestration/v2/evidence/` are
    ignored; summaries, `results.json`, cited screenshots and logs stay. The lead checks staged sizes
    before each state commit. Two unpushed state commits (3d4f3ed, 084b36e) that had swept up about
    70 MB of a qa run's traces were rebuilt without them as c3be14b and 8b497d3 (same final tree; no
    branch contained them); the local tag `v2.0.0b1` is to be remade on the new history by the `app`
    card. Why: the repository is public and its history keeps every blob forever.

22. **Optional recipe groups; GR00T is optional in the default recipe.** `tacit up` serves or reuses an
    optional group but never waits for it; the app starts when the required groups (vision, speech, llm)
    are ready. Status reports `ready` from the required groups and the app, `degraded` when an optional
    group is not ready, and each group's own state (GR00T `booting` today). Why: only the GR00T baseline
    needs GR00T; a stuck or slow robot model must not stop a plant from capturing skills, running lessons
    or training its own policies (on the CPU), and today it does (GR00T has been booting since 17:16 and
    `tacit up` on the default recipe cannot finish). "Done means" 1 still requires all nine models to
    answer; `degraded` makes the gap visible instead of hiding it. Proposed by `app`; refined by the lead
    (no wait at all for optional groups, rather than waiting and then starting the app).

23. **The hardware hold of DECISIONS 20 is lifted; GR00T gets one restart.** The stray `tt-flash`
    (pid 2215352) is now an orphan (its installer and pytest parents are gone) with SIGKILL pending, and it
    holds chips 0-2 open while blocked opening chip 3, which the hung GR00T holds. When chip 3 is released
    its open returns and the kernel kills it before it runs any code; no script runs after it. GR00T has
    spun in user space inside `from_pretrained` since 17:16 with no syscalls, so it is hung, not compiling.
    The `cli` card (chip 3's owner) stops it with `tt model stop` and serves it once more, then reports
    whether it answers and whether `tt-flash` is gone. Model stops and starts are allowed again for each
    chip's owner, after checking that no `tt-flash` or tt-installer without a pending SIGKILL is alive. The
    other half of DECISIONS 20 stays: tt-cli's suite always runs with that test deselected. Why: the risk the
    hold guarded against (a firmware tool getting a chip between a stop and a start) cannot happen any more,
    and waiting longer leaves GR00T down for no gain. If the second boot hangs too, GR00T stays down as an
    optional group (DECISIONS 22) and goes to the user.

24. **About 100 MB of a qa run in history is removed at the end, not now.** The lead's state commit
    76d9b77 swept up `.orchestration/v2/evidence/qa/regress/20261130T172526Z/` (a copied web build and
    Playwright traces, 102 MB across main's history); qa has since deleted it from the tree. The commit is
    already in v2/app, v2/robot and v2/qa, so rewriting main now would force three working branches to
    rebase and their next merges would bring it back. In Phase 4, once every card is merged and no worker
    runs, the lead writes a backup bundle of the repository, removes that path from the history of `main`
    and the v2 branches (`git filter-repo --path … --invert-paths`), checks the tree is unchanged, and records
    the before and after size. Until then STATUS lists it. Why: the repository is public once pushed, and
    history keeps every blob; doing it once at a quiet point is safe, doing it now is not.

25. **Edited-parameter previews come from the backend, not from a flag map.** The `ui` card proposed
    `run.flags` so the step panel could put the right flag into its preview of an edited command. Instead
    the app adds `POST /api/pipeline/preview` (CONTRACT 2), which renders the command through
    `tacit.commands`, and the UI drops its own `applyFlags`. Why: DECISIONS 10 and 14 make the backend the
    only renderer so the command shown is the command run; a flag map would make the UI a second renderer
    that drifts on booleans, lists, quoting and positional arguments. A local request per debounced edit is
    cheap.

26. **Nothing in Tacit, and no team session, runs `tt device status` or tt-smi against chips that models
    hold; `/api/box` reads sysfs and hwmon.** A read-only `tt device status --json` (by the `app` card, for
    box telemetry) left a tt-smi blocked in the driver for minutes, holding chips 0-2 open, until GR00T
    released chip 3. Why: a telemetry read must never be able to hang or touch a chip in use; sysfs gives
    temperature, clock and board type without opening the device (power and voltage read 0 on these p300c
    boards and are reported as `null`). CONTRACT 2b changed accordingly.

27. **GR00T's hang is tested against tt-model issue #181 before it is given up.** Its manifest (built
    2026-11-13, after v1) sets `TT_DEVICE_ID=0` and `TT_METAL_VISIBLE_DEVICES=0`, while `--device-id 3` mounts
    only `/dev/tenstorrent/3` inside the container; research `ttcli.md` lists exactly this risk (#181, fix
    #213 approved but not merged) with "GR00T on chip 0, vision on chip 3" as the fallback. In the
    `cli` card's hardware window, before H6 and H10-H17: stop vision on chip 0, serve GR00T on chip 0 (20-minute
    bound), then vision on chip 3. If both answer, the default recipe moves to that layout (the `app` card
    changes `default.toml`, regenerates the contract files and remakes the release) and the H-steps run on it;
    if GR00T hangs on chip 0 too, vision goes back to chip 0 and GR00T stays optional and down, reported to the
    user. The outcome is added here. Raised by the planning session.

28. **Every pipeline run param that has a CLI flag is rendered in the step's command.** Added to
    `commands.GRAMMAR` (app's file), as the `robot` card proposed: `task check --episodes`; `dataset build
    --workers --seed --source`; `train --policy --device --batch --lr`; `eval --workers`; `deploy --port`. All
    exist on the robot verbs already. Why: an edited value that the command does not show breaks "the command
    shown is the command run" (DECISIONS 10); today such a value lands in `unrendered` and the job falls back
    to another render. CONTRACT 4 notes that verbs take more than the main options it lists.

29. **"Run remaining steps" in the UI and `tacit run` are one server-side job.** The app adds
    `POST /api/skills/{id}/run` (CONTRACT 2), which creates a `run` job that runs the remaining stages in
    order as child jobs, with `cli` = `tt tacit run <skill> --preset P`; `tacit run` becomes a client that starts
    it and follows it; the skill step carries `run_all` with that command and the call. Why: the `ui` card
    proposed showing `tt tacit run` on a button that would run the steps one by one from the browser; then the
    command shown and what runs could drift (stages, presets, order). One job means one implementation, one
    log in both the UI and the CLI, and a Runs entry for the whole chain. Proposed by `ui`, shaped by the lead.

30. **The consent gate covers every export of a skill's data, not only raw human motion.** Exporting the
    skill, any of its datasets (scripted, human or mixed) or any policy trained from them needs the expert's
    `motion_data` consent, re-checked when the export job starts; anything with video also needs `video`
    consent. Work that stays on the box (training, evaluation, deploy) needs none. Why: every dataset and
    policy is derived from the expert's demonstration (the program, objects and order come from it), one rule
    is easy for a plant to explain and audit, and withdrawing consent then reliably stops anything about that
    person's work from leaving the box. This is what the `robot` card built (144c439); the `qa` card had
    scoped its check to raw human motion and now tests this rule.

31. **Outcome of DECISIONS 27: GR00T's current bundle hangs on this box on any chip; the layout stays.**
    Three boots on two chips (3, then 0) on different boards all stopped at the same step (right after
    `convert Qwen3VlVisionModel: done`) and spun without syscalls for 20 minutes, so it is neither tt-model
    #181 nor the chip. Vision served on chip 3 (ready in 75 s) and back on chip 0 (35 s), so the layout could
    move but has no reason to: the default recipe stays (vision 0, speech 1, llm 2, GR00T 3), GR00T stays
    optional (DECISIONS 22) and down, chip 3 is free, and the `app` card's layout branch is dropped. Why: the
    evidence points at the bundle (revision b721b26, image built 2026-11-13, after v1 ran GR00T here); fixing a
    third party's bundle is outside the team's scope. The user is told, with the evidence, and one pinned try of
    a pre-2026-11-13 revision is made if the Hub has one. Evidence: `evidence/cli/bringup.md`.

32. **New skill previews its command through the same preview endpoint.** `POST /api/pipeline/preview` gains the
    key `ingest` (no skill yet): upload and sample render `tt tacit skill ingest <video> …` with the form's title,
    expert and consent; a live webcam capture has no CLI equivalent and says so instead of showing a made-up
    command. Why: the brief asks New skill to show the equivalent command as the form changes, and DECISIONS 25
    keeps every command in the backend's renderer. Proposed by `ui`.

33. **Command blocks wrap long commands between words instead of scrolling (accepted deviation from the
    brief's section 10.5).** Copy still copies the exact single-line command. Why: a scrolled command hides its
    end under the copy button (the clipped `tt serve` the lead found on Box), and Done means 5 asks for the exact
    command visible on every step; wrapping shows all of it at every width. Raised by `qa`.

34. **Robot steps wait for the skill to be processed.** Until step 01 (turn the video into a skill) is done,
    `pipeline_state` reports task, dataset, train, eval, export and deploy as waiting ("Needs 01: process the
    video") with `run: null`, and the robot routes refuse with 409 `skill_not_ready`. Why: on an unprocessed
    skill the task check ran a placeholder program unrelated to the video and "succeeded" 4/4, a result that
    looks real and means nothing; a plant must never see a robot number that is not about its own task. Found
    by `qa`.

35. **An insert never names the container as the thing put into it.** The timeline's insert step names the
    container as `to` and the held item as `object` only when a different track is seen in that hand; otherwise
    `object` is null and the draft keeps "the item held". The writer never writes "X into X": when neither the
    clip nor the goal says what goes in, the step says what the hand does at the opening ("Reach into the candle
    jar"). Two different instances of one label (a cup into another cup, nesting bowls) stay an insert and are
    named apart ("into the other cup"). Why: the real jars run wrote "Insert Jar into Jar" because the insert step
    set `object` and `to` to the same container (`timeline.py`), so the writer only repeated what it was given; a
    step a trainee cannot follow is worse than a plain one. The fix belongs in segmentation, where tracks are
    known, not in the writer's prompt. Found by `app` on the real models.

36. **One MuJoCo for the product, the sim's own tests and the numbers we publish; small test fixtures do not
    depend on luck.** `sim/uv.lock` moves to the MuJoCo the installed package resolves (4.x today), the root
    `pyproject.toml` bounds it to that major (`mujoco>=4.0,<5`; a one-line change in app's file, made by `robot`
    with this decision), and `sim/SIM_CARD.md` names the version its numbers were measured on. Test fixtures that
    build a few episodes use privileged observations and no variation unless the test is about those, so a
    fixture never needs noisy episodes to succeed. The sim suite must pass both in sim's own project
    (`cd sim && uv run pytest tests`, as qa's regression runs it) and in the root environment. Why: at robot's M2
    head the root environment (MuJoCo 4.0.1) passed 141 sim tests while sim's locked project (MuJoCo 3.17.0)
    failed 8: three-episode fixtures under the new noisy default got one success where training needs two. Two
    physics majors meant SIM_CARD's numbers came from an engine the sim's own tests never ran. Found by the
    lead's M2 gate.

37. **No more GR00T tries on this box; the evidence goes to the user for the bundle's author.** The last lever,
    the pre-megakernel revision 36a48f0767 (2026-09-17, image `bb2d79337305`, no `GR00T_DIT_BACKEND=megakernel`),
    hung exactly like the November and September revisions: the vision tower converted at 20:37:00 ("convert
    Qwen3VlVisionModel: done in 15s"), then no log line and no `/health` for 20 minutes on chip 3. Stopped through
    tt (mesh reset, chip 3 only, 2 min 43 s) and the recipe's revision re-pulled. Why: three revisions, two chips,
    with and without the megakernel, stop at the same step. So the cause is in what every revision shares after the
    vision tower on this stack (the bundle's tt-metal v0.79.0-dev20260914 against firmware 19.17.1 is the
    leading suspect), not the megakernel DiT, the chip or tt. Further tries spend chip time without new
    information. GR00T stays optional and down. robot's GR00T baseline (M3) is reported as not run, with this
    reason. Evidence: `.orchestration/v2/evidence/lead/gr00t-premk.txt` and `gr00t-premk-boot.tsv`,
    `.orchestration/v2/evidence/cli/bringup.md`.

38. **"Watch trial N" replays the evaluated episode itself, and says so only when it matches.** A v2 route (robot
    M3; `robot` names it in CONTRACT.md and docs/API.md) streams one episode of a finished eval: the same split,
    seed, variation, observation noise and policy (the run's kept checkpoint, or the scripted expert), as frames
    for the existing arm viewer. The sim is deterministic per seed, so it re-runs the episode instead of storing
    trajectories. When the stream ends, the route compares the replay's outcome with that episode's row in the
    eval's episodes CSV and says "matches the evaluated trial", or names the difference. The UI shows Watch only
    when the route exists (no Watch on v1's `/api/robot/{id}/run`, which plays a different scene and policy).
    Why: the design brief asks to watch a trial (8.2). Seeing a failure is the fastest way for a plant engineer to
    understand a number, but only if what plays is the trial that was counted. Asked by `ui`.

39. **robot's `--source human` stretch goes ahead, time-boxed to 23:45Z.** Demonstrations are generated from the
    expert's own recorded motion, and the resulting policy is compared against one trained on the scripted expert's
    demonstrations: the same dataset size, training and eval (test-id and test-ood, paired), reported whichever way
    it comes out. A skill whose steps do not line up with its robot program is refused with the reason. Why: a
    policy learned from the human who was filmed is Tacit's core promise ("teach a robot by showing it"), and robot
    already has the real vase skill generating 98/100 demonstrations. The lead had called the card done at M3 before
    seeing that. If it is not ready for review by 23:45Z, what is done is merged behind the scripted default, and
    the rest is written up as not finished.

40. **A skill written without the language model says so, and is never rewritten behind the user's back.** When the
    writer falls back (the LLM refused or failed), the skill records which stages fell back (e.g.
    `written_without: ["llm"]`), and the skill step's summary says it plainly: "Written without the language model
    (it did not answer): the steps are the timeline's drafts and the title is a placeholder. Run step 01 again when
    the model answers." The step's existing re-run (`tt tacit skill process <skill>`) is the action. A later
    successful run clears it. Startup does not re-run the writer by itself, because the expert may have edited the
    steps since. Why: the planning session found `sk_6c666232` "ready" as "Recorded skill" with template steps,
    processed while the LLM restarted during the H-steps. Degraded processing is a designed path (DECISIONS 22),
    so this will happen to real users, and a ready skill must not hide that its content is drafts. qa's final pass
    includes a skill processed with the LLM refused and then processed again with it answering.

41. **qa's browser screenshots are kept in git once, for the final release.** Every run's text results (JSON,
    Markdown, logs, RESULTS.md, reviews) are committed. The PNGs of intermediate browser runs stay on the box,
    ignored by `.orchestration/v2/evidence/qa/pw/**/*.png`. The final release's walkthrough goes in
    `pw/final/`, one screenshot per page per theme at one width, and is committed. Screenshots already in history
    stay, because earlier reviews link to them. Why: five intermediate real-stack runs had produced 117 MB of
    near-identical full-page PNGs, more than the 77 MB DECISIONS 24 removes from history. A public repository
    should carry the evidence that backs a claim, once.

42. **Before the first push, the box's host name is scrubbed from the unpushed history, and the release is pushed.**
    The user asked the planning session to publish: push Tacit `main` and the `v2.0.0b1` tag, pin tt-cli to it, push
    the tt-cli branches and open their PRs, with step-by-step testing for each. A scan of everything not yet on
    `origin/main` found no secrets, Slack or document links, e-mail addresses or customer details, but it found the
    internal host name in 31 files (box.json evidence, prompts, notes) and a colleague's user name. v1 never
    published host names (it wrote `<box>`). A partial `git filter-repo --replace-text` over `origin/main..main` and
    the tag replaced them with `<box>` and dropped the user name; `origin/main` is untouched, so the push is still a
    fast-forward. Every sha after 228c2d9 changed again: the release `39835f2` is now `7b40637`
    (old-to-new map `evidence/lead/history-commit-map-2.txt`; backup `~/tacit-backup-20261201T1641Z-prescrub.bundle`).
    `docs/TESTING.md` is the step-by-step test plan for the release and the tt-cli PRs.

43. **Tacit is renamed TT-Robotics (2026-12-04).** The owner decided that everything named Tacit becomes TT-Robotics
    (`tt-robotics` on the command line, `tt_robotics` as the Python package, `TT_ROBOTICS_*` in the environment,
    `~/.tt-robotics` as the state directory). The rename is one pull request on top of `da88ece`. This file and the
    rest of `.orchestration/`, `deploy/team/`, the dated `STATUS.md` and `docs/TESTING.md` records and the v1 showreel
    files keep the old name on purpose: they say what happened, under the name it happened under. What also keeps it:
    tt-cli's own command names (`tt tacit`, `tt launch tacit`, `TT_TOOL_BIN_TACIT`, its `[tools.tacit]` entry and the
    `jashan/tacit-*` branches), which this repository cannot rename, and the GitHub repository URL until the owner
    renames the repository. The old names that are still read live in one module, `backend/tt_robotics/_legacy.py`:
    `TACIT_*` variables, a deprecated `tacit` console script (one line on stderr, none for `--json` or `--version`),
    `~/.tacit` and `tacit.db` read in place when the new ones do not exist, `started_by_tacit` in `run/state.json` and
    in `status --json`, the `X-Tacit-User` header and processes whose command line says `tacit`. Why a module and
    not a sweep: tt-cli PRs #140 and #141 run `tacit status --json`, `tacit up --recipe` and `tacit down` with
    `TACIT_HOME` and read `started_by_tacit`, and a demo that was started with `TACIT_*` must keep working. Delete the
    module when tt-cli runs `tt-robotics` and sets `TT_ROBOTICS_*`.
