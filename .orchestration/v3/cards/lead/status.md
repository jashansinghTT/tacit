# Status: lead

State: done
Updated: 2026-12-14 20:39 UTC

## Works

Round 1 done (v2.1.0b1, DONE-2.1.0b1). Round 2 (UX, v3 D37-D42) set up by the planning session.

- 18:37-18:38 UTC: first loop of round 2. Read PLAN "Round 2", D37-D42, ACCEPTANCE U1-U8, board (core, onboard, ui
  enabled; chips 0-2 lead, 3 core). No STOP/DONE (round-1 marker kept as DONE-2.1.0b1). core, onboard, ui started at
  18:37:52, each on step 1; nothing in review; no messages but the planner's. Read-only 18:38: 21000/21010/21020/20000
  /health 200; :8710 (2.0.0b2, pid 4189498) and :8711 (release, pid 150580) both 200; X-VLA, vision, speech, LLM up 3
  days; 235 GB free. Main checkout: the contract fixtures are clean again; an untracked cache/ remains (U8, core's).

- 18:40-18:41 UTC: ui 18:40 asked for two API shapes for U6 (evidence/ui/r2/proposal-apis.md on v3/ui). Decided D43:
  GET /serve/preflight (core; POST /serve refuses 409 'preflight' before any job; job result carries it) and GET /first
  (onboard, own module robotics/first_api.py, added to its task scope); ui's shapes are the starting contract, written
  in CONTRACT 3; owners may refine and tell me, I relay to ui. Told core, onboard, ui.

- 18:49-18:49 UTC: core 18:49 (step 1 in progress: `home`, `home migrate`, `ui --replace`) asked who adds the doc lines
  test_docs_help needs. D44: core adds the minimal reference entries and the GUIDE row itself (docs not enabled yet;
  docs rewrites prose later); `home` is a utility next to `ui`, not a stage verb; `ui --replace` stops only a process
  that answers as a TT-Robotics app on 8710-8729, never a model, shown in a test. Same rule sent to onboard.

- 18:51-18:51 UTC: onboard 18:51 built GET /first with its final shape (no health in running; newcomer = nothing runs or
  only the reference stack; try from commands.first_steps). D45: CONTRACT 3 row updated to it; ingest renders as the
  short form everywhere (onboard: commands.py + mock commands.ts + studio.spec.ts:67; ui: Skills.tsx example; qa: its
  v2 check); onboard may end cli/stack.py's `up` with the URL/ssh/Next lines. Relayed the shape to ui, the stack.py
  block to core, onboard's doc notes to docs' inbox; told onboard to take times from date -u (it wrote 18:58Z at 18:51).

- 18:55-18:55 UTC: onboard 18:55: slices 72e192d (short verbs) and 560339a (first screen + GET /first) committed on
  v3/onboard (backend 613/2, contract 96; not in review yet); a U5 pass through the release app on :8711 (demo home)
  until ~19:10: one `demo ingest`, one `demo run --preset quick`, one long-form ingest, ordinary requests to my chips
  0-2, nothing served or stopped. Approved with one request at a time (vision hang under bursts) and stop-and-tell if a
  model goes quiet. Told core to hold step 2 (stopping :8711, moving the demo home) until onboard is done.

- 19:00-19:00 UTC: onboard's U5 pass on :8711 done 18:55:36-19:00:23 (demo ingest 59 s, demo run --preset quick 1m32s
  test-id 38/50, a long-form ingest 2m15s; skills sk_806fc782, sk_1638bd38 titled 'QA onboard'). Read-only 19:00:38:
  21000/21010/21020/20000 /health 200, :8710 and :8711 200. Released core's step 2 (carry onboard's skills/run into
  ~/.tt-robotics; tell me before stopping :8710/:8711 and after). onboard's renderer switch 94a42d6 (D45); mock smoke
  running, then review.

- 19:01-19:01 UTC: core 19:01: step 1 (one home: `home`, `home migrate`, `ui --replace`) committed on v3/core 9ff6f1c
  (backend 608/1, contract 97); asked to run step 2 now. Approved, with guards: a dry run of `home migrate` against the
  real demo home and ~/.tacit first, DB row counts before and after in evidence/core/, only `demo down --keep-models`
  with the four models checked after each stop (stop and tell me if one goes down), backups intact (~/.tacit 280M, demo
  home 2.8G; 233 GB free), and a fresh `bash -l` with no TT_ROBOTICS_* showing the release app on :8710. Step 1 goes to
  review after, with step 2 as its human pass.

- 19:04-19:05 UTC: core's step 2 done (apps down 19:01:55-19:04:28). One slip, undone by core: its first migrate ran the
  worktree CLI, whose home is the checkout, copying both homes into ~/tacit-wt/v3-core and renaming ~/.tacit; core
  removed what it made, renamed the backup back and fixed it (47825b0: migrate refuses in a checkout unless the home is
  named). Verified read-only: :8710 = release pid 941394 from ~/.tt-robotics, :8711 free, four models 200; DB counts
  skillrow 9 = 5+4 (sk_806fc782, sk_1638bd38 in), jobrow 31 = 22+9, user 9 (2 added, 5 shared); backup 280M and demo
  home 2.8G intact; v3-core worktree clean. Fresh `bash -l`, 0 TT_ROBOTICS_* variables: `status` and `demo status` name
  the app on :8710 and home ~/.tt-robotics. Asked core to put step 1 in review.

- 19:07-19:08 UTC: lead loop. No STOP/DONE; no new messages; nothing in review (core 47825b0 asked to set review;
  onboard c8bb2d0 finishing its gate; ui ea981f3 on the mock). onboard and ui do not carry core's unmerged commits, so
  any merge order works. Read-only 19:08: four models /health 200, :8710 200; 230 GB free. No chip window open (core's
  chip-3 preflight proof comes after its step 3 code).

- 19:13-19:13 UTC: ui 19:13: U6 on the mock at v3/ui c8a8ae0 (Serve dialog preflight, no-free-chip holders with Stop,
  'New here' from /first; typecheck, lint, unit 107, build, mock smoke 169/169, axe light/dark; evidence/ui/r2/). Not in
  review: waits for core's preflight and onboard's /first on main for the real-browser pass. Looked at the refused
  screenshot (clear); asked ui to make the pages work on a backend without the two endpoints (404: no preflight line,
  Start enabled, no panel, no console error) so merge order does not matter, and to fix one contradicting subtitle.

- 19:15-19:15 UTC: core 19:15: serve preflight on v3/core 9bdb2bd (backend 621/1, contract 97); its API refined from
  ui's draft (kind 'unknown', pid, reason 'no_such_chip', error with consequence/actions, need, adds, 409 {error:
  {code:'preflight', detail}}). CONTRACT 3 row updated; differences relayed to ui. core's chip-3 window (D42) starts
  now: read-only refusals, then stop X-VLA and serve it again at once through the preflight; I stay off the real API
  until it says X-VLA answers. Asked core for one review SHA covering steps 1-3.

- 19:17-19:25 UTC: onboard slice 1 in review at c8bb2d0. Gate on a scratch main+c8bb2d0 (/tmp/lead-onb1, onboard's
  .venv with PYTHONPATH on the scratch): backend 616 passed, 1 skipped; contract 97; typecheck clean; vitest 104;
  studio.spec 8/8 on the mock in onboard's worktree (the scratch with a symlinked node_modules failed only on Vite's
  fs allow list for fonts; main has no web change since onboard branched). Human pass, fresh `bash -l` through the
  team's tt with TT_TOOL_BIN_TT_ROBOTICS=onboard's venv: first screen 0.5 s, by chip, three tries (spec/check/bench
  xvla), `--help` byte-identical to the release, `--json` keys as CONTRACT 3, `demo ingest`/`demo run` help. From a
  checkout the app reads Not running, so no ssh line (slice 2, after core). Merged exactly c8bb2d0 as cc010f6.
  ACCEPTANCE U4/U5 notes added (still PENDING). Told onboard and ui. docs/qa wait for core's first slice.

- 19:22-19:26 UTC: core's chip-3 proof done (evidence/core/r2/chip3.txt): refusals with nothing started (chip 3 held by
  xvla, no free chip listing 0-3 with stop commands; --dry-run --json; on a scratch app GET /serve/preflight and POST
  /serve 409 'preflight', no job), then stop X-VLA 19:21:55 and serve it through the preflight: chip 3 / port 20000
  picked, ready 22.3 s at 19:22:19. Checked 19:25:53: X-VLA container up 3 min, all four /health 200, :8710 200; real
  API open again. onboard blocked on core (correct). Asked core to put steps 1-3 in review now and do U8 next.

- 19:26-19:27 UTC: planner 19:26: tt-cli #139 squash-merged into origin/main (c48cbf4, 19:08Z); jashan/tt-robotics
  (3deb3b0) conflicts (merge-tree: supplement.toml, plus README.md and cli.py per planner). D46: cli enabled again
  (board), task.md "Round 2" written, status set running: keep jashan/tt-robotics-r1, rebase onto c48cbf4, suite, PR.md,
  build script without the #139 merge proved by staging only; the live team-tt rebuild comes once at the end with the
  v2.1.0b2 pin and an app-only restart (D33). Enabled and not done: core, onboard (blocked), ui, cli = 4 of 5.

- 19:28-19:33 UTC: core round 2 in review at fd67d98 (steps 1-3 + U8). Gate on a scratch main(with onboard)+fd67d98:
  backend 646 passed, 1 skipped; contract 99; `git status` unchanged by the suites. Human pass through the team's tt
  (TT_TOOL_BIN_TT_ROBOTICS = a wrapper on the scratch) from a fresh `bash -l`, 0 TT_ROBOTICS_*: first screen names
  :8710 (home ~/.tt-robotics) and over SSH the ssh -L line; `home`, `status`, `ui` (starts nothing) name the release
  app; `serve GR00T-N1.6 --device-id 3 --dry-run` refused (chip 3 held by xvla, stop command), with no chip asked
  refused (no free chip, four holders with stop commands), `--json` carries preflight; docker and app ports unchanged
  (evidence/lead/r2/core-r2-pass*.txt). Merged exactly fd67d98 as 15b5f50; core's CONTRACT 1 edits committed; ~/tacit/cache/
  removed (one 12-10 file). Nit to core (then done): preflight error.actions lack `command`. ACCEPTANCE U2, U3, U8 PASS,
  U1 built. docs enabled (5 enabled-not-done: core, onboard, ui, cli, docs); qa when core is done. Told docs, core,
  onboard (start slice 2), ui (real-browser pass).

- 19:33-19:33 UTC: cli 19:33: jashan/tt-robotics rebased onto tt-cli c48cbf4 (ca50d2a..22afce2, 6 commits; old head kept
  as jashan/tt-robotics-r1; checked: c48cbf4 is its base); conflicts only with tt secrets, both sides kept; suite 2265
  passed / 11 skipped / 1 failed, the same one test failing on main c48cbf4 alone (test_launchers openwebui :3080);
  ruff no new finding; PR.md updated; build-integration.sh without the #139 merge and with TT_ROBOTICS_TAG; staging
  build proven with a scratch TT_DATA_DIR (installs 2.1.0b1, 9 ready rows, co-host groups in tt model ps). Live tt
  untouched. cli blocked on the v2.1.0b2 tag (right). Answered its restart question: after the live rebuild,
  `tt robotics demo down --keep-models` then `tt robotics ui` from a plain shell (no variable), not `demo up`.

- 19:35-19:35 UTC: docs 19:35 started round 2 (main 15b5f50, test_docs_help 27 green; read-only outputs in
  evidence/docs/r2/) and asked for a ~3-min chip-3 slot (refusal, stop X-VLA, serve again). Declined the stop/serve:
  regencx's tt-lab may take a freed chip (D31) and core's chip3.txt is the same build's real output; the refusal docs may
  run now (starts nothing).

- 19:37-19:41 UTC: lead loop. core 19:37 follow-up c57c82b (one commit): gate on main+c57c82b backend 647/1, contract 99,
  tree clean; through the team's tt the dry-run lines are unchanged and `--json` actions carry `command`. Merged
  exactly as 4b3e7c2; core done. qa enabled (board, status running) and briefed: U-row tests, final-pass plan, walks
  through the tool override, no serve/stop without a window. Enabled and not done: onboard, ui, cli (blocked on the
  tag), docs, qa = 5. onboard 19:35: slice 2 at 324777b, human pass on :8710 (one ingest + one quick run, one request at
  a time, nothing served or stopped) under way.

- 19:43-19:43 UTC: onboard 19:43: slice 2 human pass on :8710 done 19:35:51-19:38:30 (sk_86b46c3b 'QA onboard: vase r2',
  its quick run tr_9af42cc6, in ~/.tt-robotics; nothing served or stopped); gating now. Read-only check: four models
  /health 200, :8710 200.

- 19:43-19:43 UTC: docs 19:43: U7 pass on v3/docs (9 commits on main 15b5f50; test_docs_help 27; walk from bash -l in
  evidence/docs/r2/r2-walk.txt); suites and ticket notes next. Allowed one `tt robotics demo up` after the rebuild, only
  if `demo status` first shows all three reference groups ready (else it would serve onto chips 0-2); until then it may
  draft from onboard's slice-2 demo up output.

- 19:44-19:47 UTC: onboard slice 2 in review at 324777b (1 commit, 2 files). Gate on main+324777b: backend 648 passed,
  1 skipped; contract 99; tree clean. Human pass through the team's tt (wrapper on the scratch) from a fresh `bash -l`,
  0 TT_ROBOTICS_*: the first screen names :8710 from ~/.tt-robotics (with ui --replace from a checkout), the ssh -L line
  only over SSH, `--json` old_home null and commands.home. Merged exactly 324777b as 6a25f22. U4/U5 notes updated (PASS
  after the v2.1.0b2 install). Told onboard (done), ui (/first fields), docs (merge main).

- 19:48-19:48 UTC: qa 19:44: U1, U4, U3 walked on main 539647b with an installed build through the team's tt, all as
  specified; nit: with chip and port both taken the refusal names only the chip and suggests the taken --port. qa now
  runs U5 load through its own app :8760 (scratch home, models read-only, ~10-15 min); OK'd, one request at a time.
  docs 19:46: v3/docs 6a3df73 (backend 645/2, contract 99, docs test 27) reviewable but for demo up quotes and the
  no-variable rerun. onboard 19:48: done; nit '1 steps' (cli/verbs.py:66). D47: docs captures demo up now via the
  override with TT_ROBOTICS_HOME=~/.tt-robotics and goes to review before the tag; the no-variable rerun after the
  rebuild verifies only. core reopened (running) for the both-taken refusal and the plural. Enabled and not done:
  core, ui, cli, docs, qa = 5.

- 19:52-19:52 UTC: docs 19:52: merged main 6a25f22 (v3/docs 34e03b9; backend 647/2, contract 99, tree clean; walk re-run
  matches, r2-walk-2.txt) but still waits for the rebuild: it had not read D47. Pointed it to the 19:49 message
  (capture demo up now via the override with TT_ROBOTICS_HOME, then review) and to date -u (it wrote 19:54Z at 19:52).

- 19:54-19:58 UTC: core's two fixes in review at 65b2e2d9 (b671a027 both holders when chip and port are taken; 65b2e2d9
  "1 step"). Gate on main+65b2e2d9: backend 653 passed, 1 skipped; contract 99; tree clean. Human pass through the
  team's tt (wrapper on the scratch), fresh `bash -l`: `serve changh95/xvla-base-p150 --device-id 0 --port 20000
  --dry-run` -> "Chip 0 is held by vision, port 20000 by xvla-base-p150", both stop commands, "Or let serve pick a free
  chip and port: tt robotics serve changh95/xvla-base-p150", exit 1, docker unchanged. Merged exactly 65b2e2d9 as
  d2d0d316. Told core (done) and qa.

- 20:00-20:06 UTC: in review: ui U6 6f928a1 (web only), docs U7 06ae211, qa slice 3 473560d (tests). A slip of mine: my
  first ui scratch path existed, the worktree add failed and typecheck/eslint/vitest/vite build ran in ~/tacit, so
  vitest ran the reference tests under .tools/ref (their temp dirs in /tmp); nothing tracked changed; I removed what it
  made (~/tacit/node_modules with only .vite/.vitest-cache, an empty web/test-results, 103 /tmp/ecc-* from 20:01), and
  checked ~/.claude settings untouched. Redone in /tmp/lead-r2-ui (main+6f928a1): typecheck, eslint clean, vitest 108,
  vite build. Real browser on a scratch app :8797 (main+ui, scratch home; stopped after), light+dark: Models' no-free-
  chip line with every holder and Stop, no New-here panel (newcomer false), Serve on GR00T N1.6: subtitle "It needs a
  free Blackhole chip, and none is free now.", the refusal with four holders, stop commands and Stop, Serve disabled,
  0 console errors, 0 non-GET requests (evidence/lead/r2/). ui's 'tt-robotics status' note: only when the backend runs
  without tt (installed apps :8710/:8760 render 'tt robotics status'); not a user bug. Mock smoke 172 running in ui's
  worktree (same web tree). qa slice 3 gated through tt on main+ui installed non-editably (scratch tool dir), no
  variable: 20 passed, 4 skipped with reasons; merged exactly 473560d as ae32c24c. docs asked for the CONTRIBUTING.md:95
  'tt-robotics setup' line before its merge.

- 20:12-20:09 UTC: ui's mock smoke 172/172 (5.9 min, ui's worktree at 6f928a1). Merged exactly 6f928a1 as cb005eb7.
  ACCEPTANCE U6 PASS (built; qa re-checks on the release). ui follow-ups for STATUS: Models' load shift (CLS 0.147, from
  round 1) and the Serve dialog growing on a bundle's first preflight. Told ui (done).

- 20:09-20:13 UTC: ui done (handoff final). qa re-checked R2-F1 fixed. Checked my scratch tool install against the new
  uv-cache memory: diff -rq of the installed tt_robotics vs main's backend shows only packaging assets, core's fixes in,
  so qa's gate ran current code. docs 20:06: CONTRIBUTING line fixed (96a6984). Gate on main+96a6984: backend 652
  passed, 2 skipped; contract 99; test_docs_help 27; tree clean; read GUIDE/README/first-steps' additions (RFC 5737
  address, `you@`); the first screen over SSH and `home` from a plain shell through the installed main build print
  what the docs show. Merged exactly 96a6984 as 35d53eb4. Asked docs for docs/API.md:343 ('tt-robotics setup') as a
  one-line follow-up. ACCEPTANCE U7 built. Next: that line, then v2.1.0b2.

- 20:13-20:21 UTC: docs a12885a (API.md one line) gated (docs test 27) and merged as 0b17f214. Planner 20:13 (user's
  request): scrub the host name before v2.1.0b2 (D48). First filter-repo run over main + tag changed GitHub's signed
  merge 82ee28cd (would need a force-push); redone on a fresh clone with --refs ^82ee28cd main v2.1.0b1: 82ee28cd an
  ancestor, 444 commits kept, only the 3 evidence first lines differ (host name -> <box>); moved ~/tacit main by soft
  reset + checkout of those 3 files (working tree status unchanged), replaced the tag (b203bcb). Scripts fixed (ad4eb588).
  0 host name / box address / SSH client address in origin/main..main and the tag. Memory saved (filter-repo with
  ^origin/main). Told qa (re-create v3/qa from new main; delete pw scratch), docs, cli. Version 2.1.0b2 (4182d1a4, D49;
  backend 653/1, contract 99 in a scratch); deploy/release.sh: release 89faaab3, tag v2.1.0b2, wheel with UI; release
  clean (0 hits) and a fast-forward. cli's window started: pin, staging, live rebuild, app-only restart on :8710.

- 20:22-20:23 UTC: lead loop. docs 20:19 scrubbed its evidence (scrub.py: host name, hostname -I addresses, both SSH ends
  -> <box>) incl. two tracked round-1 logs with the Docker bridge address; committed those (12e575b1) with D48 amended:
  Docker's default bridge (172.17.0.x, 17 tracked files) is not box-identifying and stays in history; staged diffs are
  checked for host name, LAN/cluster/SSH-client addresses (0). qa 20:21: v3/qa re-created on the new main (main..v3/qa =
  4cf4b9fd uv.lock, 7aa834e9 U6 browser tests; no old-history commit), U6 30/30 on its scratch app; I gate it against
  :8710 once it serves 2.1.0b2. cli: release checks and staging build done (2.1.0b2 89faaab), live rebuild next after
  it tells me. Box: four models 200, :8710 still 2.1.0b1.

- 20:24-20:24 UTC: qa 20:24: U7 PASS on main (83 documented commands exist; first-steps and demo read-only steps print
  what the docs show, same exit codes). ACCEPTANCE U1, U4, U5, U7 set PASS with qa's evidence (U2, U3, U6, U8 already):
  U1-U8 all PASS on main; qa's final pass re-checks on the v2.1.0b2 install. qa slice 4 gated after cli's restart.

- 20:25-20:25 UTC: cli 20:25: pin commit 09a2782 on jashan/tt-robotics (golden_version 89faaab; one fast-forward commit on
  #163's 22afce2), tt-cli suite 2265 passed / 11 skipped / 1 failed (main's own :3080 test); staging 95bda8b with a
  scratch TT_DATA_DIR: `tt robotics --version` = 2.1.0b2 (89faaab), 9 ready rows. Live rebuild (3) and app restart (4)
  under way; baseline :8710 2.1.0b1 pid 941394, 11 containers, four /health 200. Reminded cli of date -u.

- 20:26-20:28 UTC: cli 20:26: live team tt = integration 8f67ccb (same tree as staging 95bda8b); app restarted from a
  plain shell (demo down --keep-models, ui 3.1 s). My pass from a fresh `bash -l`, 0 variables: tt 1.3.1 lists
  robotics; `tt robotics --version` 2.1.0b2 (89faaab); first screen names :8710; :8710 /api/health 2.1.0b2 from
  ~/.tt-robotics (pid 1996096); four /health 200; 11 containers; pin 09a2782 = one line (golden_version 89faaab). cli
  review accepted (done). qa slice 4 gated against :8710: robotics.qa.ts 22 passed; no old-history commit, 0 host-name
  hits; merged exactly 7aa834e9 as 9bce2929. Signalled qa's final pass on v2.1.0b2 and docs' no-variable rerun.

- 20:28-20:29 UTC: docs 20:28: no-variable walk on the v2.1.0b2 install matches the docs; guarded demo up started nothing
  and ends as demo.md quotes; evidence scrubbed (0 hits, rechecked). Follow-up (not before DONE): six quoted version
  strings read 2.1.0b1 (15b5f50). ACCEPTANCE U7 row updated. docs to done.

- 20:29-20:29 UTC: docs done (handoff Final: U7 verified on v2.1.0b2; its commits in the tag). Round-2 follow-ups written in
  STATUS (docs' four, ui's two CLS items, the tt-robotics program name without tt). Waiting for qa's final pass only.

- 20:33-20:34 UTC: qa final pass A on v2.1.0b2 (installed tt only): version 2.1.0b2 (89faaab); U1, U3 (3 refusals incl.
  R2-F1; API agrees; docker unchanged), U4, U5 help, U7 doc steps as documented; web/e2e/v3 30/30, v2 97 passed / 25
  skipped (reasons) on :8710; tests/e2e/v3 57 passed / 8 skipped (reasons). Approved its next steps (CPU reference
  server :8769; one ingest + quick run through its :8760 app from the release, one request at a time).

- 20:37-20:39 UTC: qa 20:37: FINAL PASS v2.1.0b2 SHIP (installed tt only; U1, U3-U7 on the release, U2/U8 from main;
  tests/e2e/v3 57 + 3 sim passed, 8 skipped; web/e2e/v3 30/30; v2 97 passed / 25 skipped; no serve/stop); nit R2-F2
  (demo run "" -> raw 405). STATUS round-2 section rewritten as the final summary (Needs you: push main + v2.1.0b2,
  push 09a2782 to #163, the bridge-address call, 687.4 and Jira; follow-ups). ACCEPTANCE release line. Box 20:38:35:
  four models 200, :8710 2.1.0b2, qa's :8760/:8769 stopped. State commit: onboard's 5 evidence files scrubbed (box /
  client addresses in ssh -L lines -> placeholders); qa's final-r2/web-v2/shots (25 MB, 89 runner screenshots) left out,
  untracked; leak scan of everything committed = 0. DONE once qa sets done.

- 20:39-20:39 UTC: qa done (helpers stopped; its evidence clean). Every card done; wrote .orchestration/v3/DONE.

## Next

Nothing. Round 2 is done; the user's steps are in STATUS.md (Needs you). The demo stack and :8710 stay up.

## Blockers

None.
