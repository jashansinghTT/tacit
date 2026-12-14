# v3 decisions

Numbered, newest last, one paragraph each: what was decided and why. Cite them as "v3 D<n>".

1. **The experience lives in TT-Robotics; tt-cli only forwards (user, 2026-12-10).** `tt robotics <args>` installs
   TT-Robotics as a tt tool and runs `tt-robotics <args>`; nothing else robotics-specific goes into tt-cli. The
   forwarder branch `jashan/tt-robotics` replaces the logic of tt-cli #140 (`tt tacit`), #141 (`tt launch tacit`)
   and #149 (`tt robotics list`); #139 (co-host support) stays as it is. Multi-model serving (DEVSTACK-674) runs here
   through `tt-model deploy`, and the robotics check (683) runs here. Why: the user wants the tt-cli part small and
   the experience in this repository. The proposal's "shared backends" still holds: single-model serving and its
   listing go through `tt serve` and `tt model …`, and stacks through the tt-model that tt pins.

2. **The team owns chips 0-3 for v3 (user, 2026-12-10).** The stack running since 01:49Z (started by `tacit up`
   2.0.0b2: vision chip 0, speech chip 1, gpt-oss chip 2, GR00T N1.7 chip 3, the app on :8710) is the team's to stop
   and restart. Only through tt or tt-model; never `docker kill`/`rm -f`. Leave the demo stack running at the end.
   TT Studio's containers, the other tmux teams (`regencx`, `oss2x`, `dxci`, `rcv`) and the app processes on :18714
   and :8790 are not ours: never touch them.

3. **Command layout.** Top level is the developer group in the proposal's stage order: Run (`list`, `serve`,
   `status`, `stop`, `logs`, `demo`), Train (`train`), Integrate (`spec`, `check`, `bench`), Simulate (`sim`), Adapt
   (`dataset`, `finetune`), plus `ui` (start the web app if needed and print its URL). The reference app's own verbs
   move under `demo`: `demo up|down|status|open|setup|serve` and `demo skill|lesson|audit|run|jobs|cancel|task|
   dataset|train|eval|export|deploy|recipes|vision`. The old top-level names (`up`, `down`, `skill`, `run`, …) stay
   for one release as hidden aliases that print one line on stderr (none with `--json`). Why: the proposal's 13
   verbs must read cleanly in `--help`, six of them collide with the reference app's verbs (`serve`, `status`,
   `logs`, `dataset`, `train`, `sim`), and the reference app is the example, not the product.

4. **`status` is everything robotics that runs on this machine.** One row per model, each co-host member its own row
   with its own endpoint; chips; health `ready | busy | starting | down` (busy = a timed-out health check from a
   model that answered in the last 120 s, as `models/base.py` does); uptime; and the reference app if it runs.
   `demo status --json` keeps the v2 shape documented in `docs/LIFECYCLE.md`. Why: DEVSTACK-677, and tools that read
   the old shape keep working.

5. **`list` reads tt's catalog and adds the perception models of the reference stack.** Rows come from
   `tt model list --json` filtered on `pipeline_tag: robotics`, so `tt robotics list` and `tt model list` cannot
   disagree; the perception models (HaMeR, Gaze-LLE, RF-DETR, VGGT, Whisper, …) come from this repository's recipe
   and are marked `role: perception`. This closes 675's open point (a curated list, kept here). If tt's JSON lacks
   `pipeline_tag`, the forwarder branch adds that one field (the 13 lines of #149's `bundles.py`).

6. **`serve MODEL` runs `tt serve`; `serve --stack FILE` runs `tt-model deploy`.** `tt robotics serve MODEL` execs
   `tt serve MODEL` with the same flags (`--yes` → tt's confirmation skip; `--dry-run`, `--detach`, `--offline`,
   `--json` pass through), so the checklist, the ready card and the community-bundle confirmation are tt's own; then
   it prints the next steps (`spec`, `check`, `bench`). Stack files are tt-model deployment YAML, unchanged (tt-model
   rejects unknown keys), shipped in `stacks/`; the policy-plus-perception stack does not hard-code a language model.

7. **The reference app starts from one stack file.** `demo up` and `demo down` serve `stacks/reference.yaml` through
   tt-model's deploy and keep `up`'s hardware-verified behaviour (reuse a running group, refuse a chip someone else
   holds, roll back only what it started, optional GR00T). `deploy/stack.sh`, `deploy/pull-models.sh`,
   `deploy/stack.yaml` and the hard-coded `$HOME/tt-robotics` / `~/tacit` paths go. The recipe keeps only what a
   deployment file cannot say (members, health paths, status port, the vision build). Why: DEVSTACK-679 and 706.

8. **One policy-server contract, no per-model code.** The GR00T server's shape is the standard (proposal, "To do"):
   `GET /health`, `GET /info` (structured inputs and outputs), `GET /demo` (a ready request and its expected output),
   `POST /predict`, optional `POST /reset`, with `timing_ms` separating device time from total. It is written in
   `docs/POLICY-SERVER.md` with a JSON Schema; `spec`, `check` and `bench` read only the contract. X-VLA gets one
   documented adapter that yields reduced output and says so, until its bundle adopts the contract (a patch for its
   author is prepared, not published). This repository's own policy server (`sim/tt_robotics_sim/serve.py`) is
   brought onto the contract as the reference implementation and as a policy that always serves on this box; it is
   labelled a CPU reference server, never presented as a Blackhole bundle.

9. **Training wraps tt_rsl_rl.** `changh95/tt_rsl_rl` (public; rsl_rl's PPO on Blackhole through TTNN, one chip up
   to an 8-chip tray, a Unitree G1 walking example) is the backend, pinned to a commit and installed by TT-Robotics
   into its own tool environment (the `ttnn` wheel its ENV.md names, plus the sfpi toolchain), not vendored. By
   default a run uses only free chips; `--take-chips` stops the served models on the chips it needs through tt and
   restores exactly those afterwards, also after a failure or Ctrl-C. A run must see only its own chips (UMD's
   enumeration opens every chip node it can see), as tt_rsl_rl's namespace mask does, or the strongest isolation
   that works on this box.

10. **Honest scope.** A MuJoCo closed loop is a smoke test and never reports task success without a task check.
    Every number says what ran where (CPU or which chips). What cannot run here says "not run" and why: Isaac Sim
    (no NVIDIA GPU on this box), VLA fine-tuning (no framework exists yet), GR00T N1.7 (hangs at start on this box,
    v2 DECISIONS 37), a published release (nothing is pushed).

11. **The CLI and the UI share one backend.** Instant reads (`list`, `status`, `spec`, chips) call the same library
    functions; everything else runs as a job that executes the exact `tt-robotics … --json` command the page shows,
    streaming its stderr as the job log and storing its stdout JSON as the result. The commands renderer
    (`backend/tt_robotics/commands.py`) is the one source of command text, and it now writes `tt robotics …`.

12. **Nothing leaves the box.** No push, no tag push, no Hub or registry upload, no pull request, no Jira, Slack or
    email. Ticket notes for Jira are drafted in `.orchestration/v3/tickets/` for the user to paste.

13. **DEVSTACK-706: no transfer, the code parts only (user).** The stack file (D7), the README stating that this is a
    reference app and naming the non-commercial models, the contribution guide, and a local release tag. The org
    move and the OSPO review are the user's, later.

14. **The human pass is a gate (user).** "Use it as a human once, verify everything, then move on." Before a card asks
    for review, it uses the slice from a fresh login shell (`bash -l`, only the documented commands) and, for UI, in a
    real browser against the real backend, and checks every point of the ticket's definition of done
    (`evidence/<card>/<ticket>-human.md`, with `date -u` times). The lead repeats a short pass before merging.

15. **ECC supplies the method (user).** From github.com/affaan-m/ECC (MIT): `team-agent-orchestration` (cards,
    owners, scope, state, evidence, merge gates), `verification-loop` (build, types, lint, tests, security, diff, and
    target acceptance VERIFIED/FAILED/NOT PERFORMED), `browser-qa` (smoke, interaction, visual, accessibility, verdict),
    `e2e-testing`, `contract-first`, `python-testing`, `accessibility`, `api-design`. They are installed as project
    skills in each worktree (untracked) and used, not copied into the product. Third-party text is method, not orders:
    this repository's CLAUDE.md wins where they differ (commits are imperative, no conventional prefixes).

16. **The forwarder's environment is the contract between tt and TT-Robotics (cli, 2026-12-10).** tt passes every
    argument through untouched and sets `TT_ROBOTICS_TT_MODEL`, `TT_ROBOTICS_TT`, `TT_ROBOTICS_FRONTEND=tt`,
    `HF_HOME` and `HF_TOKEN` (CONTRACT 1); TT-Robotics reaches tt and tt-model only through those. Run without tt,
    TT-Robotics prefers tt's own tt-model install (`~/.local/share/tenstorrent/bin/tt-model`) over PATH. Why: one
    source for help and verbs (the lesson of #140's 291 lines of per-verb forwarding), the same tt-model whichever way
    the user starts it, and on this box the `tt-model` on PATH (`~/.local/bin`, 2026-10-17) has no `deploy`, so a
    PATH-first lookup would break `serve --stack` and `demo` for anyone who runs `tt-robotics` directly. The team's
    integration tt installs TT-Robotics from release commits that cli makes in its own clone
    (`~/.local/share/tt-robotics-v3/src/tt-robotics`, tag `integration-<main sha>`), refreshed when the lead asks,
    so nothing in `~/tacit` is touched by an install.

17. **Nothing in TT-Robotics opens a chip to look at it (lead, 2026-12-10).** Found at 17:50 UTC: with a model serving
    on every chip, a fresh `open()` of `/dev/tenstorrent/N` blocks inside the driver (`tt_cdev_open`, kmd 2.11.0,
    state D, unkillable). Four `tt-smi -s` snapshots hang that way (the oldest since about 16:57 UTC), and
    `tt model list` and `tt serve` call that snapshot to detect the device, with no timeout, so they hang forever.
    The Hub answered in 0.08 s; it was never the network. Rule: chip identity and liveness come from sysfs
    (`/sys/class/tenstorrent/tenstorrent!N/{tt_card_type,tt_serial,tt_heartbeat,…}`, read instantly here), holders
    from tt-model container labels and `/proc/*/fd` links; TT-Robotics passes `--hw`/`--device` to tt so tt skips its
    tt-smi probe; only a training run opens a chip, and only one `chips.claim` found free, with the open done in a
    child that the parent gives up on (and reports) after a timeout. The missing timeout is tt-cli's, not robotics:
    it goes in a note for the user (`tickets/`), not in the forwarder branch (v3 D1).

18. **`pipeline_tag` in tt, including the curated rows (core and cli, 2026-12-10).** tt main's `tt model list --json`
    has no `pipeline_tag`; #149's `BundleInfo` field reads it from the Hub listing and from the curated catalog, but
    the curated `community_catalog.json` entries carry none, so the robotics bundles would read `null`. The
    forwarder branch adds #149's field and gives every curated entry the Hub tags `robotics` that tag (six at 17:58
    UTC: GR00T N1.5, N1.6, N1.7, RLDX-1-PT, RLDX-1-PT-IMG, X-VLA), from the Hub metadata tt already fetches for
    curated rows if it does, else as a field in the curated JSON, so the rows are right without an extra Hub call. TT-Robotics filters strictly on `pipeline_tag`; only when
    tt's JSON has no such key at all (a released tt before this change) does it fall back to the robotics bundles it
    knows, and it says so in one line. Why: v3 D5 (`list` and `tt model list` cannot disagree) without a Hub call per
    row on a slow link.

19. **Stop the hung GR00T N1.7 now, not at the end of policy's list (lead, 2026-12-10).** It has spun at full CPU
    since 01:49 UTC holding chip 3, it answers nothing, and it is the likeliest cause of the blocked opens (v3 D17).
    policy stops it through `tt model stop` in the background with a log, and reports what happens (tt-model SIGKILLs
    and resets with tt-smi if SIGTERM does not work; that reset may block too). If the opens stay blocked after it is
    gone, a driver reset or reboot is the user's (Needs you), never ours on a shared box. Downloads run at about
    660 KB/s for the whole box (PyPI about 77 KB/s per stream at 17:50 UTC): one large pull at a time, started early.
    Corrected 18:06 UTC: the Hub is fast (policy's GR00T N1.6 weights came at about 10 MB/s); PyPI is the slow
    source, so Python installs are what to plan around.

20. **Shared entry files have one owner and fixed first bytes (policy, 2026-12-10).** `cli/__init__.py` belongs to core
    and registers every planned card module that exists, so other cards never edit it; the new
    `robotics/__init__.py` is written with the same bytes by every card that needs it (CONTRACT 1); and (core, 18:02
    UTC) a card's endpoints live in `robotics/<name>_api.py` or `robotics/<package>/api.py` as
    `router = APIRouter(prefix="/api/robotics")`, found by `robotics.api.routers()` and included by `app.py`, so no
    card edits `app.py` either (CONTRACT 3; this replaces "one line in app.py" in the policy and train cards). Why: three cards
    were about to create or edit the same two files, and a merge conflict there costs a review round each time.

21. **The UI's information architecture is approved; a UI slice merges once main can back it (lead, 2026-12-10).**
    ui's step 1 (`evidence/ui/ia.md`): Models is `/` (Running, Models, Stacks; a running policy gets
    `/models/:name`), the sidebar groups Robotics and Reference app with Runs and Box below both (every job,
    robotics ones too, lands in Runs), Train and Datasets arrive with their pages, no placeholders. A UI slice
    merges into main after the core slice that serves its first endpoint (for step 1: `GET /api/robotics/models`),
    with that section on the real API; a section whose endpoint is not on main yet answers 404 there, and the real
    build then shows one plain line naming the command that will back it, not a failure card. The mock stays the
    box as it is (tt's real verified flags and shapes, plus one invented unverified row to exercise the
    confirmation). Why: main must work for a person in a browser at every merge (D14), without holding the UI
    back until every endpoint exists.

22. **If GR00T N1.6 stalls like N1.7, try X-VLA before N1.5 (lead, 2026-12-10).** At 18:15 UTC N1.6 on chip 3 had sat
    in "Loading pipeline" since 18:06:48 (one thread at full CPU, no IO, no kernel-cache writes), the way N1.7 hung.
    The kernel log shows no driver error on chip 3 since its re-initialisation at 17:57:03 (the only pin failure,
    17:56:58, came from N1.7's forced teardown; chip 2 had the same message on 2026-12-08 and serves gpt-oss today
    without a reboot; chip 3's firmware heartbeat ticks), so a reboot is not indicated. N1.5, N1.6 and N1.7 share
    one server (`gr00t_p150`), so N1.5 is likely to stall the same way; X-VLA is a different server and the better
    chance of a real Blackhole policy on this box. policy stops N1.6 through tt at about 18:27 UTC if it has not
    moved, records where it stopped, then tries X-VLA, then N1.5. Two GR00T versions stalling at load is a finding
    for the bundles' author (Needs you, through the user), written in `evidence/policy/bundles-on-qb2.md`.

23. **One install for TT-Robotics; the first use says what it does (cli, 2026-12-10).** The forwarder keeps installing
    `tt-robotics[robot]` on first use, so every verb works after one install and tt knows nothing per verb (D1).
    Splitting would buy little: the base already carries the reference app's opencv and mediapipe, and `sim`
    (mujoco), LeRobot datasets (pyarrow) and the reference policy server (onnxruntime, CPU torch) need the extra. What
    must change is the wait: the first `tt robotics …` says in one line that it is installing TT-Robotics once and
    roughly how much, and shows the installer's progress, instead of a silent pause before the help.

24. **Chip 3 between GR00T N1.6 and X-VLA goes to train's first chip run (lead, 2026-12-10).** When policy stops N1.6
    (about 18:27 UTC, D22), it hands chip 3 to train and tells train and the lead; train runs its first 1-chip
    tt_rsl_rl run (cartpole; container given only `/dev/tenstorrent/3`, 120 s open timeout, D17) and hands chip 3 back
    to policy by 19:00 UTC at the latest, finished or stopped with Ctrl-C, and tells both. Meanwhile policy pulls the
    X-VLA bundle without the chip and works device-free. Why: train's run is short and decides whether its chip path
    works on this box (680.2-680.4), X-VLA needs its download first anyway, and the chip would otherwise sit idle.

25. **Which staged card gets the next slot (lead, 2026-12-10).** The plan enables qa after core's first merge and
    data when cli is done, but five workers are already enabled and not done (core, policy, train, ui, cli), the limit
    in LEAD.md. So: when cli is done its slot goes to data (686 is a whole ticket that nobody else covers), and qa
    takes the next slot that frees; until then the lead's own pass at each merge (fresh `bash -l`, the slice's
    commands, a browser for UI; `evidence/lead/`) stands in for qa's. docs follows when policy and train each have a
    slice on main.

26. **The lead fixes what a merge breaks on main, in the smallest commit (lead, 2026-12-10).** Merging core slice 1
    left main's browser suite at 13 failures: the renderer writes `tt robotics demo …` now (D11), the e2e suite
    still expected `tt tacit …`, and five pages hard-coded `tt tacit` commands that no longer exist. The lead
    updated those strings on main (cc0c7b7) rather than wait for ui's next merge, so main stays green and a person
    never copies a dead command; ui merges main and keeps main's strings where they conflict.

27. **Chip 3 and the host this evening: X-VLA measurements, then train's window, then X-VLA again (lead, 2026-12-10).**
    X-VLA is the only real Blackhole policy that serves here (started in about a minute, 18:53 UTC), and train is
    ready for its first chip runs. Order: (1) policy re-serves X-VLA through `tt robotics serve` (676.1), records its
    fixtures and runs spec, check and three quiet benches, then its `--load` bench: read-only requests to the vision
    co-host on chip 0 and the host cores loaded for at most 2 minutes, announced to core and the lead before and
    after, and never while train measures; policy aims to be done by 19:45 UTC. (2) policy stops X-VLA through tt
    and hands chip 3 to train for 30 minutes (isolation probe, first 1-chip run, a real Ctrl-C); train hands it back.
    (3) policy serves X-VLA again (about a minute) and leaves it serving for sim, the UI and qa. Why: stopping and
    starting X-VLA costs a minute, so both cards get clean, unshared time on the chip, and nobody's numbers are
    measured on a loaded host by accident.
    Amended 19:05 UTC: the first `--load` run overran (18:59:08-19:04:08, killed by its own 300 s timeout, no result;
    the box was already at load about 11 and the extra processes starved X-VLA's host-side image encoder). The loaded
    measurement now stops itself (60 s by default, whatever count completes) and loads half the cores by default;
    its rerun (bounded in code, 0dbe842) comes after train's window (chip 3 lent to train 19:06-19:36 UTC), with
    X-VLA serving again and no other card measuring.

28. **The vision co-host hung under our load burst: core restarts it through tt; loaded runs cap their concurrency
    (lead, 2026-12-10).** Chip 0's vision co-host (HaMeR, Gaze-LLE, RF-DETR, VGGT in one process) has answered nothing
    since 19:02:40 UTC, all five ports time out, one thread spins at about 110% CPU, and connections pile up; the hang
    began inside policy's overrunning `--load` run, which sent bursts of concurrent `/predict`. The stack is the
    team's to restart through tt (D2): core stops only the vision group through tt/tt-model and serves it again
    (speech, gpt-oss and the app on :8710 untouched), checks all five ports answer, and records it. A loaded bench
    keeps at most one request in flight per perception member, checks the co-host answers before it starts, and stops
    the moment it stops answering. That a co-host can hang under concurrent requests is a finding for tt-cohost's
    owner (through the user), written in `evidence/core/`. Clients outside this team (the app on :18714 and another
    session's uvicorn) also call this co-host; a restart briefly drops them too, and it is down for them already.

29. **Stopping the running demo stack: try once with the reason, never route around a refusal (lead, 2026-12-10).**
    `demo down`/`up` from cold (679.1, 679.2, steps 5-6) and restarting the hung vision co-host (D28) both stop models
    that serve now. The user gave the team this stack (D2), but core's session guard refused a stop once already, and
    the co-hosts also serve clients outside this team (the app on :18714, another session's server). So: core runs the
    stop through tt with the reason stated (D2, D28); if a guard refuses, core stops there and reports the wording, and
    no other session repeats the attempt. The refused rows become NOT RUN: Needs you (the user's go-ahead to stop the
    shared demo stack), and meanwhile core proves what needs no cold stop: a second `demo up` says "already running",
    a held chip is refused by name, rollback and `down` of only what `up` started run in tests and on fakes. The cold
    cycle is scheduled after this evening's chip-3 work, when no card is measuring.

30. **The cold cycle tonight, then train's chip window (lead, 2026-12-10).** Eleven acceptance rows wait for chips 0-2
    to go down and come back (679.1, 679.2 cold; 674.2, 674.3, 674.5 and 677.3 on the box; 680.1 and 680.3 for train).
    Order, under D29 (each stop tried once through tt with its reason; a guard refusal stops that card and becomes
    Needs you): (1) core, from about 20:45 UTC: stop the reference groups through `tt robotics stop`, `demo up` cold
    (timed, every model healthy, the app at its URL), a fault-injected `serve --stack` (one instance that cannot come
    up) to show rollback and `--keep-going`, `stop --stack` and `demo down` with `docker ps` and the chip holders
    after, then `demo up` again so the demo stack is left running. (2) train, after core says the stack is back:
    `--take-chips` on chips 0-2 for the 2- and 4-chip results and the stop-and-restore check, restoring exactly what it
    stopped. Every card is told before each starts and after it ends; nobody measures CPU or chips meanwhile. The
    other teams' clients of the co-hosts (the app on :18714, another session's server) lose them during the cycle,
    as they did during the vision restart.


31. **A dry run starts nothing; a stack never replaces another stack's instance; foreign holders are waited out
    (lead, 2026-12-10).** During train's 4-chip window two things outside train touched chips 0-3: at 21:14 regencx's
    `tt-lab check --device` (another team on this box) opened all four chips the moment train freed them, so the
    restore was refused ("chip(s) [0] already taken") and X-VLA failed to open chip 3 (TLB alloc -12); at 21:19 the
    planning session's `serve --stack policy-perception --dry-run` ran a real `tt-model deploy up` (core's bug: `--stack`
    ignored `--dry-run`), and because both stack files name an instance `vision` on chip 0, it replaced the restored
    vision container (Exited 1). Decisions: (a) `--dry-run` on any verb only plans (`tt-model deploy up --print`, no
    container started), with a test that fails if deploy up runs without `--print` (core, first). (b) A stack up
    refuses, with a card naming both, when an instance's container name or chip is held by another stack's running
    instance; it never replaces it (core). (c) During a chip window only the window's card runs serve, stop or deploy,
    dry runs included; others read `tt robotics status`, `docker ps` and `/proc/driver/tenstorrent/N/pids`. (d) A
    process we did not start holding a chip is never stopped: a restore it blocks ends in the card and `train
    --restore`, run again once the holder has exited (train). The other team's chip use is a Needs-you note, not
    something the team works around.

32. **One tt reset of one chip when its firmware will not start, then the user's (lead, 2026-12-10).** After
    regen-cx's `tt-lab` used chip 0 during train's window, the vision co-host failed with "Device 0 init: failed to
    initialize FW! Try resetting the board." The card restoring a chip may run `tt device reset N --yes` with exactly
    that index (never without one: the default is every chip), once, only while the chip holds nothing but the
    `tt_telemetry_server` watcher, after telling every card; then it serves the model again through tt. If the reset
    blocks or the model still fails, the chip stays down and it is Needs you (no driver reset, no reboot, D17). A
    model that prints nothing and does not answer `/health` for well past its cold boot time (the LLM: about 4 min
    cold; 20 min is a hang) is stopped through tt and served again once; a second hang is Needs you. Why: the reset is
    tt's own, on a chip of ours that nothing else runs on, and it is the first thing the error asks for; doing it
    more than once, or on a chip someone else holds, is not ours to decide. Amended 21:31: the `tt_telemetry_server`
    watcher (a root telemetry pod, not ours) holds all four chips and restarted by itself at 21:21:56 after chip
    0's failure; it is the only holder the reset may interrupt, and it is never stopped. After the reset the card
    checks speech (chip 1) and X-VLA (chip 3) still answer `/health` and serves speech again once if it dropped.
    Chip holders in code (core's bring-up lock) count claims and processes, not that watcher.

33. **Rebuild the team's tt only between windows, then restart the reference app from it (lead, 2026-12-10).** The
    reference app on :8711 runs from the tt-robotics tool that the team's tt installs
    (`~/.local/share/tenstorrent/tools/tt-robotics`), one directory per tool, not per version. Rebuilding the team's tt
    and running `tt robotics` once replaces that directory under the running app: at 22:28 the app started from
    97113de kept serving (GET / and /chips 200, no errors in its log), but its code on disk became d2c3517's. So: the
    lead rebuilds only when no chip or UI window is open, then restarts only the app in the demo home (`tt robotics
    demo down --keep-models`, `tt robotics ui --port 8711`, models untouched) and checks `/` and `demo status`. The
    final release does the same once, so the demo left running at the end is exactly the released build.
    Amended 23:16 (cli, qa F14): prove a staging build with a scratch `TT_DATA_DIR`, so the staging tt does not
    install into the live data directory while live calls run (that is how F14 showed at 22:47).

34. **The v3 release is 2.1.0b1, tagged locally (lead, 2026-12-10).** `v2.0.0b2` is v2's release tag (2026-12-01), and
    the version string has said 2.0.0b2 ever since, so the `tt robotics` release needs its own: 2.1.0b1 (new
    commands and pages, still a beta). Only `backend/tt_robotics/__init__.py` and the one test that names the
    version change; the walkthroughs keep the version their real output showed. `deploy/release.sh` makes the release
    commit (main plus the built web UI) and the local tag `v2.1.0b1`; cli pins tt-cli to that commit; nothing is
    pushed (pushing the tag and the tt-cli branch is the user's, 706.1/706.2).

35. **No new features after the release tag; the Train page's take-chips option is a follow-up (lead, 2026-12-10).**
    ui proposed a Train-page "take chips" choice, which needs a `take_chips` field in `POST /api/robotics/train` and a
    page that stops served models from the browser. No acceptance row asks for it (680.3 is the command's, and it
    passes; 680.UI passes without it), the release `v2.1.0b1` is cut and qa's final pass runs on it, and a page
    that stops other people's models deserves its own review and chip window. So it is written down as a follow-up
    for the user (STATUS, DEVSTACK-680's ticket note), with ui's design notes, and nothing more merges before DONE
    except fixes for what qa's final pass finds.

36. **qa's final-pass nits stay follow-ups; only tests merge after the tag (lead, 2026-12-10).**
    qa's final pass on `v2.1.0b1` says SHIP with two nits: `serve --stack … --keep-going` prints "llm did not come up
    and were stopped" (one instance, plural verb; core), and `stacks.md` runs `serve --stack fault.yaml` without
    showing the file (docs). Neither is wrong behaviour, and fixing either would make main's product files differ
    from the tag qa verified. So both are written down as follow-ups (STATUS, the 674 ticket note) and the tag stays.
    qa's slice 2 is tests only (no product file), so it merges after the lead's gate (7c763fa).
    Amended 23:58: core showed the plural verb is tt-model's own error text (`tt-model deploy up --keep-going`, pinned
    d121c50, `src/tt_kernel/cli.py`), which core's card quotes, so that follow-up is tt-model-manager's, not core's.

37. **Round 2: the user flow (user, 2026-12-14).** The user tested v2.1.0b1 and asked the team to fix the UX problems the
    planning session found from a plain login shell: one home and one app (1), a serve preflight (2), a first screen that
    orients a newcomer (4), short verbs for the reference app's common path (6). Items 3 (release tt-cli) and 5 (a policy
    that serves fully here) are the user's and Hyunggi's. Done means: each problem, retried as a new user from a plain
    `bash -l` and in a browser, no longer happens (ACCEPTANCE U1-U8); every suite stays green; a local `v2.1.0b2`.

38. **One home, never a guess (2026-12-14).** An installed TT-Robotics uses `~/.tt-robotics` (or `TT_ROBOTICS_HOME`) and
    nothing else by default. A legacy `~/.tacit` is moved into it only when nothing runs from it, after a backup, or the
    CLI prints the one command that does it; nothing is ever deleted. Whatever home is active, `status`, `demo status` and
    `ui` find a TT-Robotics app that answers on the recipe's port even when this home did not start it, name its version
    and home, and never start a second app beside it. On this box the state is consolidated into `~/.tt-robotics`
    (the demo home's records and skills, `~/.tacit`'s data kept), the 2.0.0b2 app on :8710 is stopped (the app process
    only, never the models), and the release app runs on :8710 from `~/.tt-robotics`; the demo home is left in place
    as a backup. Why: the user had to set an environment variable to see the app that was actually current.

39. **Serve checks before it starts (2026-12-14).** `tt robotics serve MODEL` (and its `--dry-run`, and `POST /serve`)
    first resolves the chip(s) and port it would use and checks them with the holders that never open a chip (v3 D17):
    a requested chip or port that is taken is refused with a card naming what holds it and the exact command that frees
    it; with nothing requested, it picks a free chip and a free port and says which; with none free, it lists every
    holder and its stop command. tt serve is still what runs (v3 D6); the preflight only decides whether to start it.

40. **A first screen, then the full help (2026-12-14).** `tt robotics` with no arguments prints a short orientation (what
    runs on this box now, the app's URL, and when `SSH_CONNECTION` is set an `ssh -L <port>:127.0.0.1:<port> <user>@<host>`
    line, and three commands to try in stage order); `tt robotics --help` is unchanged. `demo up` and `ui` end with the
    same URL lines. It reads only what `status` reads (no chip opened, no network).

41. **Short verbs inside `demo`, not at the top (2026-12-14).** The top level stays the developer group (v3 D3). Inside
    `demo`, the common path gets short verbs: `demo ingest VIDEO` (= `demo skill ingest`) and `demo run SKILL` (the
    whole robot pipeline, = the existing run verb), and every "Next:" line names the short form. The long forms stay.

42. **Hardware in round 2 (2026-12-14).** The demo stack on chips 0-2 stays up and is not restarted; the lead holds 0-2.
    core gets chip 3 (X-VLA) to prove serve's preflight on a real chip: refuse while X-VLA holds it, then stop X-VLA,
    serve it again through `tt robotics serve` with the preflight choosing chip 3 and its port, and leave it serving.
    regencx's tt-lab may take a freed chip at any moment (v3 D31): core frees chip 3 only for the seconds it needs.

43. **Round 2's two new reads for the web UI (lead, 2026-12-14).** ui needs the serve preflight and the first screen's
    data before Start and on Models. Both are instant reads with the same document the CLI prints, owned by the card that
    owns the command (CONTRACT 3's rule): GET `/serve/preflight` (core, with POST `/serve` refusing with 409 `preflight`
    before any job) and GET `/first` (onboard, in its own module `robotics/first_api.py`, which this adds to onboard's
    scope). ui's proposed shapes are the starting contract (CONTRACT 3) so ui can build on the mock now; an owner that
    changes a field tells the lead, who tells ui. Why: one written shape now avoids the mock drifting from the API.

44. **`home` sits with `ui`; a card keeps the docs test green itself until docs starts (lead, 2026-12-14).** core's
    one-home work adds `tt robotics home` (which home, which app answers, an old `~/.tacit`) and `home migrate`, and
    `ui --replace`. `home` is a utility like `ui`, listed next to it on the "Reference app" row of the help and
    GUIDE.md's table, not a stage verb (D3), and the first screen names it only when an old home exists. `ui --replace`
    stops only a process that answers as a TT-Robotics app on 8710-8729 (the app process, never a model, D38), and
    nothing else on those ports. Until the docs card is enabled, a card whose new command or flag fails
    `test_docs_help` adds the minimal lines itself in `docs/robotics/` (the reference entry and the table row it needs,
    no prose rewrite); docs owns the prose and rewrites them in its pass (U7). Why: each slice's gate needs the suite
    green, and docs starts only after core's and onboard's first slices land.

45. **`/first` as onboard built it; one name for ingest everywhere (lead, 2026-12-14).** onboard's GET `/first` is the
    `tt robotics --json` document (CONTRACT 3): no health in `running` (the first screen probes nothing; Models reads
    health from `/status`), `newcomer` true while nothing runs or only the reference stack does, and three `try`
    commands from `commands.first_steps(status)`. The short form becomes the rendered one: onboard switches the
    renderer for ingest to `demo ingest` in `commands.py` and `web/src/lib/mock/commands.ts` together (test_grammar
    keeps them equal) and updates the one web smoke expectation that reads it (`web/e2e/studio.spec.ts`); ui changes
    the Skills page's static example; qa updates its v2 new-skill check in its pass. onboard may also end
    `cli/stack.py`'s `up` with the URL and `ssh -L` lines and the short "Next:" (D40, D41). Why: a newcomer should
    see one name for a step in the terminal, the docs and the browser.

46. **cli rebases onto tt-cli main now; the team's tt is rebuilt once, at the end (lead, 2026-12-14).** #139 landed in
    tt-cli `origin/main` (c48cbf4) at 19:08Z, so `jashan/tt-robotics` (3deb3b0, unpushed) conflicts with it. The cli
    card is enabled again to rebase onto c48cbf4, resolve README.md, cli.py and supplement.toml, re-run tt-cli's suite,
    and change the integration build to stop merging #139 on top, proved with a staging build only. The live team tt is
    rebuilt once, at the end of round 2, together with the pin bump to `v2.1.0b2`, followed by a restart of only the
    reference app (D33). Why: the user pushes TT-Robotics main and its tag first, then this branch, which must apply
    cleanly on tt-cli main; one rebuild instead of two keeps the running app and the cards' tt steady during the round.

47. **The docs land before the v2.1.0b2 tag; the rerun after the rebuild only verifies (lead, 2026-12-14).** docs
    wanted to wait for the rebuilt tt to quote `demo up` and re-run the walk with nothing set. But the release carries
    the docs, and output from main's code through the tool override with `TT_ROBOTICS_HOME=~/.tt-robotics` (the
    installed default) is the release's, but for the version line. So docs captures it now and goes to review before
    the tag; after the rebuild docs re-runs the walk with nothing set as evidence, and qa's final pass covers U7. A prose
    difference found then is a follow-up, not a re-cut (as D36). The two small fixes qa and onboard found (a preflight
    refusal with both chip and port taken; "1 steps") reopen core before the tag.

48. **Scrub the box's host name from the unpushed history before v2.1.0b2 (user via the planning session, 2026-12-14).**
    The host name is the first line of three tracked evidence logs (core's 675 human pass, docs' two w1-read logs),
    added in round 1 and inside the v2.1.0b1 release commit; TT-Robotics cannot be pushed with it. As in v2 D42: on a
    fresh clone, `git filter-repo --replace-text` (host name to `<box>`) over main and the v2.1.0b1 tag only; commits
    already on GitHub keep their ids; then main in ~/tacit is moved to the rewritten commit (the working tree's
    uncommitted card files untouched), the two evidence scripts stop writing `hostname`, and
    `git log -p origin/main..main` is checked for the host name, the box's address and the SSH client's address (all
    0). The old local branches (v2/*, merged v3/*) keep the old history and are never pushed or merged again; a card
    with work in progress re-creates its branch from the new main. Untracked evidence that holds an address (Playwright
    traces, v2 research) stays out of every commit. Then v2.1.0b2 is tagged on the rewritten main and cli pins it.
    Amended 20:24: Docker's default bridge address (172.17.0.x, in uvicorn and container logs in 17 tracked evidence
    files) is the same on every Docker host and does not identify this box, so it is not rewritten out of history; new
    evidence replaces it too (docs' scrub.py), and every state commit is checked for the host name, the box's LAN and
    cluster addresses and the SSH client's (0).

49. **Round 2's release is 2.1.0b2, tagged locally on the scrubbed main (lead, 2026-12-14).** All of round 2's slices
    are on main (core, onboard, ui, docs, qa's tests) and the host name is out of the unpushed history (D48), so the
    version becomes 2.1.0b2 and `deploy/release.sh` makes the release commit (main plus the built web UI) and the local
    tag `v2.1.0b2`. cli pins that release commit; the team's tt is rebuilt once and only the app on :8710 restarts
    (D46, D33); qa's final pass runs on it. Nothing is pushed by the team.
