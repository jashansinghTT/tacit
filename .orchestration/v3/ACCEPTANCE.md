# v3 acceptance: every ticket's definition of done, and how it is checked here

One row per definition-of-done point of each ticket in DEVSTACK-673, in the ticket's words (shortened), adapted to v3 D1
(the experience lives in TT-Robotics; `tt robotics …` forwards to `tt-robotics …`). Status: `PENDING`, `PASS`
(evidence path), `FAIL` (what failed), or `NOT RUN` (why, and whose it is). The owning card makes an item pass; `qa`
confirms it independently on the real stack; the lead keeps this file current.

"Human" means checked by using it as a person would: a fresh `bash -l`, only the documented commands, and for UI a
real browser on the real backend (v3 D14).

Release v2.1.0b1 (local tag, 1e4a07f): 76 of 82 rows PASS; qa's final pass on the release, SHIP (`evidence/qa/final/README.md`).
The six that are not: 678.2, 678.4 (published), 678.5 and 706.1 need you; 683.4 is outside v3 D1; 686.2 has no VLA
fine-tuning on Tenstorrent hardware yet.

## DEVSTACK-674 — several models from one deployment file (here: `serve --stack`, `stop --stack`, `demo`) — core

| # | Done means | How it is checked here | Status |
|---|---|---|---|
| 674.1 | The tt-model in use includes `deploy` | tt's pinned tt-model (d121c50) has `deploy up/down/status`; `tt robotics serve --stack` uses that binary | PASS: tt's pinned tt-model has `deploy up/down/status` and TT-Robotics uses it (D16); exit 7 with a tt-model without deploy (`evidence/core/674-679-human.md`, lead `evidence/lead/core674-pass.txt`) |
| 674.2 | Bringing up a deployment file exits 0 only when every endpoint answers | `tt robotics serve --stack stacks/policy-perception.yaml` (X-VLA + the vision co-host; GR00T stalls at load here, D22) (and tt-model-manager's two examples where chips allow) on this box; a deliberately unreachable instance makes it exit non-zero | PASS cold: `serve --stack reference` started all three groups with one `tt-model deploy up` and exited 0 only once every endpoint answered (3m 58s) (`evidence/core/cold-cycle.md`); qa on the release v2.1.0b1, fresh home, as stacks.md writes it: 3m 42s, exit 0, every endpoint (`evidence/qa/final/README.md`) |
| 674.3 | A failed instance rolls the deployment back with one failure card naming it; `--keep-going` keeps the rest | fault-injected instance (bad port or missing model) on the box and in tests | PASS on chips: a stack with an instance that cannot come up exits 1 in 14 s and rolls back with one card naming `llm`; `--keep-going` keeps the rest (`evidence/core/cold-cycle.md`; card fixed in d0f0676); qa on the release: fault stack exit 1 in ~12 s, one card naming llm, rollback; `--keep-going` kept vision (`evidence/qa/final/README.md`) |
| 674.4 | Listing a deployment's instances as JSON (chips, port, base URL, health) | `tt robotics status --json` filtered by `--stack FILE` | PASS: `status --stack reference --json` lists the instances with chips, ports, containers, endpoints and health (`evidence/core/674-679-human.md`, lead `evidence/lead/core674-pass.txt`) |
| 674.5 | Stopping a deployment stops every instance | `tt robotics stop --stack FILE`, then `docker ps` shows none of them | PASS: `stop --stack reference` stopped vision, speech and llm in 7 s; `docker ps` showed only X-VLA, which the stack did not start (`evidence/core/cold-cycle.md`); qa on the release: 7.0 s, exit 0, X-VLA kept, chips 0-2 free (`evidence/qa/final/README.md`) |
| 674.6 | Tests: flag conflicts, pull-missing step, JSON shape, with a fake tt-model | `backend/tests` / `tests/contract` | PASS: `backend/tests/test_robotics_stacks.py` (19) and `tests/contract` with a fake tt-model |

## DEVSTACK-675 — the `tt robotics` group and `tt robotics list` — core (+ cli)

| # | Done means | How | Status |
|---|---|---|---|
| 675.1 | `tt robotics --help` shows the group and its subcommands in developer order | human: `tt robotics --help` through the forwarder build | PASS: through the integration tt (tt-cli jashan/tt-robotics 0a811a1 + #139, TT-Robotics main 22bdfb6) from a fresh `bash -l`: `tt --help` lists `robotics`; `tt robotics --help` is TT-Robotics' own help, Run then Reference app; exit codes pass through (`evidence/lead/fwd675-pass.txt`, 19:14 UTC) |
| 675.2 | On this box, `tt robotics list` shows the GR00T and X-VLA bundles and nothing that is not a robotics model (perception models marked as such, v3 D5); today the Hub tags six (GR00T N1.5, N1.6, N1.7, X-VLA, RLDX-1-PT, RLDX-1-PT-IMG; v3 D18) | human | PASS: 6 policies + 5 perception rows, nothing else (`evidence/core/675-human.md`, lead `evidence/lead/core675-pass.txt`); through the integration tt, which reports `pipeline_tag`, the filter is strict: 17 Hub-tagged robotics bundles (6 verified, 6 more community policies, 5 perception), nothing else (`evidence/lead/fwd675-pass.txt`) |
| 675.3 | Verified and unverified bundles differ visibly in the table and in `--json` | human + test | PASS: `✓ verified` vs `unverified` in the table, `verified` in `--json`, the speech co-host is the unverified row; test with an unverified row (`evidence/core/675-human.md`, lead `evidence/lead/core675-pass.txt`) |
| 675.4 | `tt robotics list` and `tt model list` return the same data for the same model | test comparing both JSONs on this box | PASS: 11 models compared on this box, 0 different (verified, cached, hardware) (`evidence/core/675-human.md`, lead `evidence/lead/core675-pass.txt`); `test_an_installed_bundle_is_one_row_with_tt_s_data` |
| 675.5 | Tests cover the filter and the JSON shape | tests | PASS: `backend/tests/test_robotics_list.py` (21 tests) |
| 675.UI | The Models page lists the same rows, with the same verified marking, and shows the command | human, browser | PASS: the Models list on main's real API shows the same 11 rows, ids and order as the API, Verified/Unverified at a glance, the catalog's tt command copyable (`evidence/ui/675-ui-human.md`; lead's look on the real backend `evidence/lead/ui-step1-real-home-light.png`, merged a729af3) |

## DEVSTACK-676 — `tt robotics serve` — core

| # | Done means | How | Status |
|---|---|---|---|
| 676.1 | Serving a GR00T bundle ends with a ready card and an answering endpoint | human on chip 3; N1.7 hangs here (v2 D37), so the first GR00T that starts on this box (N1.6/N1.5), else NOT RUN with the evidence | PASS with X-VLA: `tt-robotics serve changh95/xvla-base-p150 --device-id 3` from a fresh `bash -l` ran `tt serve` unchanged, tt's ready card in 19.8 s, endpoint answering, next steps printed (`evidence/policy/serve-xvla.log`, 18:57 UTC). GR00T: NOT RUN, N1.7 and N1.6 stall at load on this box (`evidence/policy/bundles-on-qb2.md`; the bundles' author, through the user) |
| 676.2 | `serve --stack` brings up the shipped stack file | human | PASS cold: `serve --stack stacks/reference.yaml` brings the shipped stack up from nothing (`evidence/core/cold-cycle.md`); qa on the release from a fresh home: 3m 42s, exit 0 (`evidence/qa/final/README.md`) |
| 676.3 | An unverified bundle asks for confirmation; `--yes` skips it | human + test | PASS: tt's warning and `[y/N]` in a terminal, `n` serves nothing; refusal card and exit 2 without a terminal or with `--json`; `--yes` passed to tt unchanged (test) (`evidence/core/676-human.md`, lead `evidence/lead/core676-pass.txt`) |
| 676.4 | `--dry-run`, `--detach`, `--offline`, `--json` behave as on `tt serve` | test with a fake tt + human `--dry-run` | PASS: `--dry-run` is tt's plan, `--offline`, `--json`, `--detach` as on `tt serve` (`evidence/core/676-human.md`, lead `evidence/lead/core676-pass.txt`) |
| 676.5 | Same tt-model invocation as `tt serve` for the same input | test (recorded argv of `tt serve` vs `tt robotics serve`) | PASS: both give `tt-model --verbose serve changh95/GR00T-N1.6-3B-p150 --detach --device-id 3` on this box; `test_the_cli_hands_tt_serve_exactly_what_was_typed` (`evidence/core/676-human.md`, lead `evidence/lead/core676-pass.txt`) |
| 676.UI | Serve from the Models page: confirmation for unverified, the command, a live log, the ready state | human, browser | PASS: confirmation for an unverified bundle and the command on main's API (`evidence/ui/675-ui-human.md`); a real serve from the reference app's Models page (:8711, the team's tt 97113de) on 22:10 UTC: Stop on X-VLA, then Serve from the catalog; the job log streamed tt's checklist live (container started 22:10:24, server started 22:10:44, endpoint answering 22:10:49) and the ready card said `It answers at http://127.0.0.1:20000` (no `/v1`); stop to ready 33 s, through tt, no refusal (`evidence/core/676ui-2210/`) |

## DEVSTACK-677 — `tt robotics status`, `stop`, `logs` — core

| # | Done means | How | Status |
|---|---|---|---|
| 677.1 | With a policy and a perception stack running, one row per model incl. each co-host member, right chips and endpoints | human on the box | PASS: 19:01 UTC, X-VLA on chip 3 and the reference stack: 9 rows, each co-host member its own row, chips and endpoints match docker (`evidence/core/677-human.md`, lead `evidence/lead/core677-pass.txt`) |
| 677.2 | `--json` gives the same data in a stable shape | test + fixture | PASS: `{models, app, free_chips, command}`, each row a stable shape pinned by `test_status_json_is_stable`; GET /api/robotics/status the same (`evidence/core/677-human.md`, lead `evidence/lead/core677-pass.txt`) |
| 677.3 | `stop --stack FILE` stops everything the stack started and nothing else | human (a model started outside the stack keeps running) | PASS: both `stop --stack` runs left X-VLA (chip 3, not the stack's) serving; a reused instance is left running (test) (`evidence/core/cold-cycle.md`); qa on the release: X-VLA kept, nothing of the stack left (`evidence/qa/final/README.md`) |
| 677.4 | A model in a long request shows as busy | human (hold a long request on a co-host member while `status` runs) + test | PASS: S2 Pro `busy` (the co-host's device_owner) during a 25.5 s TTS request, then `ready`; the 120 s rule tested (`evidence/core/677-human.md`, lead `evidence/lead/core677-pass.txt`); qa confirmed independently after train's window (S2 Pro busy 21:42:03-16 during a 16.2 s TTS, then ready; Whisper ready throughout; `evidence/qa/after-windows.md`) |
| 677.5 | Tests cover a co-host container fixture with several published ports | tests | PASS: `backend/tests/test_robotics_status.py` (21 tests) on recorded vision (21000-21004) and speech (21010-21013) co-hosts |
| 677.UI | Running models on the Models page: busy/ready/down, Stop and Logs with their commands | human, browser | PASS: Running on the real box, one row per model and co-host member as the API, ready on the box and busy/starting/down with their reason on the mock, Logs with real lines and `tt robotics logs NAME --follow`, Stop with its command and what it frees up to the confirmation (`evidence/ui/677-ui-human.md`); Stop pressed for real on the reference app's Models page at 22:10 and 22:44 UTC stopped X-VLA and freed chip 3 (`evidence/core/676ui-2210/`, `evidence/ui/slot-2244/`) |

## DEVSTACK-678 — co-host support (dependency)

| # | Done means | How | Status |
|---|---|---|---|
| 678.1 | tt-model-manager #214 and #215 merged | merged 2026-11-30 | PASS (GitHub) |
| 678.2 | The co-host runtime lives in the tenstorrent org | still `jashansinghTT/tt-cohost` | NOT RUN: Needs you (org move) |
| 678.3 | tt-cli's pinned tt-model can serve a co-host package | tt-cli main pins d121c50 (since #144); served on this box in v2 upstream step 5 | PASS (v2 evidence/upstream/5-hardware-check.md); re-checked by core |
| 678.4 | Vision co-host built by `tt-model package`, published, outputs match standalone | built and checked (pcc 1.0) in v2 upstream step 3; not published | built: PASS; published: NOT RUN: Needs you |
| 678.5 | `tt serve` of the published speech co-host package on a clean QuietBox 2 with released tt-cli | needs #139 released | NOT RUN: Needs you (#139 released and the speech package published, 678.4); nothing left for the team: the integration build serves the speech co-host in the reference stack (674.2) |

## DEVSTACK-679 — `tt robotics demo` — core

| # | Done means | How | Status |
|---|---|---|---|
| 679.1 | `demo up` ends with all models healthy and the app at the printed URL | human, cold, on this box (8 of 9 if GR00T N1.7 still hangs: say so) | PASS cold, twice: `demo up` in 4m 54s and 3m 57s, exit 0, all nine models ready, the app at the printed URL (`evidence/core/cold-cycle.md`); confirmed independently by qa from a fresh home following demo.md (22:54-23:04 UTC, `evidence/qa/687-679.md`) |
| 679.2 | `demo down` leaves no demo containers or processes and frees all four chips | human + `docker ps`, `/dev/tenstorrent` holders | PASS: `demo down` in 11 s; no demo container or process left, chips 0-2 free by the driver's holders, nothing on the app's port (`evidence/core/cold-cycle.md`); confirmed independently by qa from a fresh home following demo.md (22:54-23:04 UTC, `evidence/qa/687-679.md`) |
| 679.3 | Running `up` twice does not start a second copy | human | PASS: a second `demo up` says already running and starts nothing (`evidence/core/674-679-human.md`, lead `evidence/lead/core674-pass.txt`); confirmed independently by qa from a fresh home following demo.md (22:54-23:04 UTC, `evidence/qa/687-679.md`) |
| 679.4 | A new person starts and stops it from the documentation alone | qa, following `docs/robotics/` only | PASS (qa, 22:54-23:04 UTC, `evidence/qa/687-679.md`): `docs/robotics/demo.md` alone, from a fresh home: `demo up` cold in 4m 21s (exit 0), a second `demo up` starts nothing, `demo open`, `demo status`, `demo down` in 8.5 s with chips 0-2 free and nothing on :8711; the stack then brought back from the demo home (4m 12s, app on :8711). Nit F16: `demo up` names the old setup command (core) |
| 679.5 | Output says reference app, not a product; names the non-commercial models | human | PASS: "an example of what the chips do together, not a product" and the licences (HaMeR/MANO and VGGT non-commercial) in `demo up`/`status` output (`evidence/core/674-679-human.md`, lead `evidence/lead/core674-pass.txt`) |
| 679.6 | `deploy/stack.sh`, `deploy/pull-models.sh`, hard-coded paths replaced by a stack file | grep + review | PASS (main ea23c0b): `deploy/stack.sh`, `pull-models.sh`, `stack.yaml` and the v1 scripts are gone, the stack is `stacks/reference.yaml`, scripts derive the repo root (9e0f717), and qa F10's leftovers are gone (22eab70: the showreel's defaults and the vision co-host's README/tt-model.yaml paths come from the checkout). `git grep` outside the team's own tooling finds one doc example left, `docs/SPEC.md` (`~/tt-robotics/data/`, docs card); `deploy/team/**` is the team's tooling (706) |

## DEVSTACK-680 — `tt robotics train` — train

| # | Done means | How | Status |
|---|---|---|---|
| 680.1 | The framework's results on a QuietBox 2 written down: which tasks, how long, how many chips | `evidence/train/qb2-results.md`, from runs on this box | PASS for one chip, NOT RUN for 2 and 4 chips: one chip written (cartpole 32.6 s to return 500, pendulum, tracking12, g1-walk 2.2-3 s/it, the env bridge; taken at host load 8-14, so upper bounds; `evidence/train/qb2-results.md`). 2 and 4 chips were tried in train's `--take-chips` window (21:01-21:40): tt-metal 0.81.1 does not know this board's B850M-C motherboard and places no physical grouping for the mesh (TT_FATAL in the fabric), so multi-chip runs do not open here; a tt-metal fix, not ours (main 1e6f6e3 gives runs their groupings and true mesh shape for when it lands) |
| 680.2 | `train` runs at least one task end to end on this box and produces a checkpoint | human | PASS: cartpole trained end to end on chip 3 (return 500, checkpoint) and on the CPU (`evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`, lead `evidence/lead/train-pass.txt`); qa confirmed on the CPU through `tt robotics` (5 iterations, checkpoint, playback with an honest 1/4 task check; `evidence/qa/after-windows.md`) |
| 680.3 | With models served: only free chips, or with the flag stop and restore them; never opens a held chip | human + tests (holders, claims, namespace isolation) | PASS (main 1e6f6e3): a run uses only free chips in a container that sees only its chips, holders read without opening a chip; with `--take-chips` the models tt serves on the named chips are stopped through tt (8 stops in 3 takes, no guard refusal), trained, and the same models served again on the same chip, port and container name, with a restore record first and refusals before anything stops (a chip held by something tt does not serve; a stack instance that could not come back) (`evidence/train/680.3-take-chips.md`). During the 4-chip take another team's process grabbed the freed chips and the restore ended in the card plus `train --restore`, as designed (D31) |
| 680.4 | Ctrl-C stops cleanly and releases the chips | human (SIGINT mid-run; chips free after; served models restored) | PASS: a real Ctrl-C on a chip run stops after the iteration with a checkpoint, exit 130, chip free and no container left (`evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`); on the CPU too (lead `evidence/lead/train-pass.txt`); restoring served models: with `--take-chips`; with `--take-chips`, a failed run restores what it stopped and `train --restore` finishes a run that was killed (on the box in the window); a kill or Ctrl-C during a take-chips run is tested on a fake tt only |
| 680.5 | The trained policy loads and runs in the framework's simulator | human (`sim --checkpoint`, a video) | PASS: `sim --checkpoint` plays a trained tt_rsl_rl policy in its simulator with an MP4, G1 too (`evidence/train/680.5*`, lead `evidence/lead/train-pass.txt`) |
| 680.6 | A walkthrough covers one task from start to checkpoint | docs | PASS (main 8136eed): `docs/robotics/train.md` takes cartpole from the task list to a checkpoint and playback, run from `bash -l` through the team's tt, plus `--take-chips` and `--restore` from train's real window (`evidence/docs/walkthroughs.md`) |
| 680.UI | Train page: free/held chips, start, progress, checkpoint, playback | human, browser | PASS (one chip): on the CPU (ui step 2, `evidence/ui/680-ui-human.md`, qa's confirmation) and on a chip from the reference app's pages at 22:44-22:46 UTC: chip 3 freed by Stop on the Models page, shown FREE on Train, a 30-iteration cart-pole on chip 3 with the live log, curve and checkpoint, CPU playback with an honest task check (0 of 64 after 30 iterations), the chip released after (`evidence/ui/slot-2244/`); multi-chip runs from the page not tried (2/4 chips do not open on this board, 680.1) |

## DEVSTACK-681 — policy-server contract — policy

| # | Done means | How | Status |
|---|---|---|---|
| 681.1 | Contract written, agreed with the bundle author, published in tt-model-manager docs | written here; agreement and publishing: NOT RUN: Needs you (Hyunggi, tt-model-manager PR) | PASS (written: `docs/POLICY-SERVER.md`, `schemas/policy-server/`); agreement with the bundles' author and publishing in tt-model-manager's docs: NOT RUN: Needs you |
| 681.2 | X-VLA serves a structured `/info` and a `/demo` that passes against its own server | a patch for the bundle, tested against the X-VLA server on chip 3 if it starts; publishing: Needs you | PASS for the patch checked device-free (`evidence/policy/xvla-contract.patch`, `xvla-patch-check.txt`); on the chip it needs the author's rebuilt image and publishing: NOT RUN: Needs you |
| 681.3 | All four bundles pass a device-free contract check against recorded responses | `tests/fixtures/policy/*` + test | PASS: all four bundles pass the device-free check (GR00T derived from their code, X-VLA recorded on chip 3) (`evidence/policy/681-human.md`; lead `evidence/lead/policy-pass.txt`: N1.7 PCC 1.0) |
| 681.4 | No per-model code to read a bundle's inputs, outputs or timing | review + test (adapter for X-VLA is the one documented exception until 681.2 lands) | PASS: `test_the_library_has_no_per_model_code`; X-VLA through the one documented adapter (contract "reduced") |

## DEVSTACK-682 — `tt robotics spec` — policy

| # | Done means | How | Status |
|---|---|---|---|
| 682.1 | With N1.5, N1.6 or N1.7 served, the right cameras, state, actions and horizon (1 camera/16 for N1.5-1.6; 2 cameras x 2 frames/40 for N1.7) | human on a served GR00T if one starts; recorded `/info` for all three | PASS on recorded `/info` for N1.5, N1.6, N1.7 (1 camera/16; 2 cameras x 2 frames/40); a served GR00T: NOT RUN, N1.6 and N1.7 stall at load here (`evidence/policy/682-human.md`, `bundles-on-qb2.md`) |
| 682.2 | `--json` stable and documented | test + docs | PASS (`evidence/policy/682-human.md`; `--json` documented in `docs/POLICY-SERVER.md`) |
| 682.3 | No policy running → says so and points to `tt robotics serve` | human | PASS (`evidence/policy/human-pass-raw.txt` 18:43:57) |
| 682.4 | No per-version GR00T code | review | PASS (no per-version code; drift and per-model tests) |
| 682.5 | Tests use recorded `/info` from each bundle | tests | PASS (tests on recorded `/info` of each bundle) |
| 682.UI | Spec tab of a running policy | human, browser | PASS: the served X-VLA's spec on its page, on the real API (ui 19:59, policy 20:18; `evidence/ui/682-ui-real-spec-xvla-light.png`); main 89bec1f |

## DEVSTACK-683 — `tt robotics check` — policy

| # | Done means | How | Status |
|---|---|---|---|
| 683.1 | With a GR00T bundle served, passes and reports action shape and timing | human (GR00T if one starts; the reference server always) | PASS on the CPU reference server and on X-VLA (chip 3): shape and timing split client/server/device (`evidence/policy/683-human.md`, lead `evidence/lead/policy-pass.txt`); a GR00T: NOT RUN, none starts here |
| 683.2 | A wrong observation (missing camera, wrong frame size, wrong state width) fails naming the field | human + tests | PASS: a missing camera fails as `images.image3 missing camera`, a wrong state width as `state.state ... expected 8; got 25`, exit 1, nothing sent (`evidence/policy/683-human.md`, lead `evidence/lead/policy-pass.txt`) |
| 683.3 | `--print` emits a curl command that works when pasted | human (paste it) | PASS: the `--print` curl pasted into a shell gets X-VLA's answer (lead `evidence/lead/policy-pass.txt`) |
| 683.4 | `tt model check` on a robotics bundle sends the same request | via the forwarder (cli) or NOT RUN with the reason (v3 D1) | NOT RUN: `tt model check` lives in tt-model-manager/tt-cli, outside v3 D1; what it should send is written (`evidence/policy/tt-model-check.md`): Needs you |
| 683.5 | Tests use recorded `/demo` and `/predict` | tests | PASS (tests on recorded `/demo` and `/predict`) |
| 683.UI | Check tab: run, field errors, copy curl | human, browser | PASS: a check run on the served X-VLA and its curl; a wrong observation names each field, sends nothing and no longer crashes the page (qa F2 fixed, `evidence/ui/qa-f2-f5-ui.md`, `683-ui-real-*.png`); main 89bec1f |

## DEVSTACK-684 — `tt robotics bench` — policy

| # | Done means | How | Status |
|---|---|---|---|
| 684.1 | A policy served alone: numbers consistent with its model card | human (GR00T if one starts; otherwise the policy that serves, with the card's numbers cited) | PASS with X-VLA served alone: p50 about 116-129 ms, consistent with its card's breakdown (`evidence/policy/684-human.md`); a GR00T: NOT RUN |
| 684.2 | `--load` with the perception stack running: degraded numbers and the control rate | human, with core's stack up | PASS: `--load` with the vision co-host answering and 8 busy host processes: p50 115.9 -> 768.6 ms (6.6x, X-VLA's image encoder is on the host CPU), 10 Hz control 3 -> 14 of 30 actions stale, co-host healthy throughout (`evidence/policy/684-human.md`, `bench-xvla-load.json`) |
| 684.3 | Device time read correctly per server (`timing_ms.device` GR00T, `timing_ms.inference` X-VLA) | tests on fixtures + human | PASS (GR00T `timing_ms.device`, X-VLA `timing_ms.inference` through the adapter; tests on fixtures + X-VLA live) |
| 684.4 | Repeatable within a stated tolerance across three quiet runs | human, three runs | PASS: three quiet runs, p50 within 3.7 % (stated tolerance 10 %) (`evidence/policy/bench-xvla-quiet-{1,2,3}.json`) |
| 684.5 | A walkthrough explains the output | docs | PASS (main 8136eed): `docs/robotics/bench.md` explains every number `bench` prints, how the control rate is worked out, and `--load`, on real output from X-VLA |
| 684.UI | Bench tab: run, split latencies, control rate, alone vs loaded side by side | human, browser | PASS: on X-VLA's page in the reference app (22:46 UTC, `evidence/ui/slot-2244/`): Bench alone, 50 requests, 0 errors, client p50 110.6 / p95 164.1 ms, server and device split, control rate 182.8 Hz pipelined; one bounded Bench with load (47 s, D27) showing quiet and under load side by side (client p95 114.6 ms quiet vs 1334.3 ms loaded with 8 busy CPU processes and 4.8 perception requests a second; control rate 261.7 vs 22.5 Hz; 0 errors); qa confirmed Bench alone in a real browser (`evidence/qa/ui-step2.md`) |

## DEVSTACK-685 — `tt robotics sim` — train

| # | Done means | How | Status |
|---|---|---|---|
| 685.1 | A served GR00T policy in a MuJoCo closed loop for a full episode with no errors | human if a GR00T serves here; the loop is also run on the reference server | PASS on the reference server, GR00T NOT RUN (main 1e6f6e3): `tt robotics sim MODEL` drives the Robot Lab's MuJoCo scene with a policy server on the contract; against the reference server full episodes with 0 holds and the task check done (train, and the lead's pass: 2/2 episodes, 540 steps, `evidence/lead/train2-pass.txt`). GR00T N1.5/N1.6/N1.7 stall at load on this box (`evidence/policy/bundles-on-qb2.md`). X-VLA is refused from its /info with exit 7, naming the widths the scene cannot give (its 20 action values are raw model space) |
| 685.2 | Connects to Isaac Sim on an NVIDIA GPU (same machine or network) | the bridge, tested with a loopback fake env; Isaac itself: NOT RUN (no GPU here) | PASS for the bridge, tested with tt_rsl_rl's loopback environment over TCP (`evidence/train/685.2*`); Isaac Sim itself: NOT RUN, no NVIDIA GPU on this box |
| 685.3 | Never reports task success for the smoke test unless a task check is configured | test + human | PASS: a run without `--task-check` is labelled a smoke test and reports no task success; with it, task success from the program's tasks; pipelined re-queries, one retry, hold on a failed query, give up after five (tests; train's and the lead's passes) |
| 685.4 | A walkthrough covers both simulators | docs | PASS for MuJoCo, Isaac Sim NOT RUN here (main 8136eed): `docs/robotics/sim.md` runs a served policy in the Robot Lab's MuJoCo scene (`sim MODEL` on the reference server, smoke test and `--task-check`), plays a checkpoint, and shows an environment served over tt_rsl_rl's bridge; Isaac Sim is a runbook (the hardware it needs, how it connects over the bridge), not run on this box (no GPU) |
| 685.UI | Sim tab (served policy) and checkpoint playback (Train) | human, browser | PASS (main cdbb34e): the model page's Sim tab runs a served policy in the Robot Lab's MuJoCo scene: on a CPU reference server a smoke test (540/540 steps, no task claim) and a task check (1 of 1), steps, queries, holds, round trip and the video (ui `evidence/ui/sim-685/`, the lead's browser pass light and dark); X-VLA gets the honest exit-7 card (the scene cannot feed it); checkpoint playback on the Train page (680.UI). The job status still reads 'Failed' for that exit-7 answer (a nit, noted for core) |

## DEVSTACK-686 — `tt robotics dataset` and `finetune` — data

| # | Done means | How | Status |
|---|---|---|---|
| 686.1 | Validates a LeRobot dataset and a ROS bag against a served model's spec, mismatches by field | human + tests (fixtures: a matching and a mismatching dataset of each kind) | PASS: a LeRobot dataset and a ROS 2 recording validated against the served X-VLA's spec: the matching one fits, the mismatching ones name each field (missing camera, wrong state width 9 vs 8, missing instruction, wrong action width 7 vs 20), exit 1 (`evidence/data/686-human.md`, lead `evidence/lead/data-pass.txt`); real data (slice 2, main f4f3f6f): NVIDIA's GR00T droid_sample fits N1.7 once the suggested `--map` pairs its two cameras, a 6-DoF SO-101 dataset is a misfit by field against X-VLA, and Hub AV1 video cameras are decoded (pusht, 25,650 frames to MCAP in about 6 s; `evidence/data/686-slice2-human.md`, lead `evidence/lead/data2-pass.txt`) |
| 686.2 | `finetune` runs end to end and the checkpoint is servable | no VLA fine-tuning framework exists: the job shape, chip rules and a clear "not available" for GR00T-class models; NOT RUN (Q1 2027) unless a backend exists | NOT RUN: no framework fine-tunes a VLA policy on Tenstorrent hardware yet (planned Q1 2027 by the bundles' author); `finetune` has the job shape, chip claims, and exits 7 with the reason and what to do meanwhile (`evidence/data/686-human.md`, lead `evidence/lead/data-pass.txt`) |
| 686.3 | The hardware a fine-tuning job needs is documented | docs | PASS in the command: `finetune --list` states per model family what a job needs (an estimate with its method, e.g. GR00T N1.x about 48 GB for a full AdamW fine-tune: 2+ chips); the guide: docs (`evidence/data/686-human.md`, lead `evidence/lead/data-pass.txt`) |
| 686.4 | A walkthrough from data preparation to serving | docs (as far as it runs) | PASS as far as it runs (main 8136eed): `docs/robotics/datasets.md` and `finetune.md`: validate against a served policy, convert, validate the copy, and fine-tuning's honest answer (not available on these chips yet, what a job would need) |
| 686.UI | Datasets page: validate, convert, field errors | human, browser | PASS (main 89bec1f): validate against the served X-VLA and a spec on disk, field errors named, convert, validate the copy, fine-tuning not available with why (`evidence/ui/686-ui-human.md`); the lead's pass: NVIDIA's droid_sample against N1.7 names both cameras and the `--map` to pair them. With core's 23e769f merged, a dataset that does not fit keeps its result and shows the fields table (`evidence/lead/ui-does-not-fit-mock-light.png`; qa's 78e5b99 tests it); qa confirmed on main 2edb86c (field errors against a spec on disk, a fitting dataset, fine-tuning's why-not; `evidence/qa/ui-step2.md`) |

## DEVSTACK-687 — docs — docs

| # | Done means | How | Status |
|---|---|---|---|
| 687.1 | A first-time user completes the first walkthrough (list, serve, spec, check, bench) without help | qa follows it on this box | PASS (qa, 22:49-22:54 UTC, `evidence/qa/687-679.md`): `docs/robotics/first-steps.md` followed exactly as written through the team's tt 0354739: stop, `serve --dry-run`, serve X-VLA on chip 3 (ready in 19.5 s), spec, check, a check with its own and with a wrong observation, `--print`, `--record`/`--recorded`, bench; X-VLA left serving on :20000. One finding in the commands, not the docs: F15 (`spec --recorded` suggests a check command that fails; policy) |
| 687.2 | Every shipped command has `--help` and a walkthrough, and they agree | test | PASS: `backend/tests/test_docs_help.py` (26 cases) checks every shipped command's `--help` options against its walkthrough's reference table both ways; it caught train slice 2's new options before the merge and passes on main 8136eed |
| 687.3 | The contribution guide is published and linked from this README and the tt-cli README | in the repo and the forwarder branch; publishing: Needs you (push) | PASS in the repo and the forwarder branch; publishing NOT RUN: Needs you (push). `CONTRIBUTING.md` (repos, where each command's code lives, adding a policy on the contract) is on main and linked from the README; the tt-cli README's `tt robotics` row links it (cli a0ab6f1 on `jashan/tt-robotics`, suite 2100 passed / 11 skipped; not pushed) |
| 687.4 | The blog draft is ready for review | `docs/robotics/blog-draft.md` | PASS: `docs/robotics/blog-draft.md` (about 1,200 words, numbers from the evidence, what comes in Q1 2027) is ready for review |

## DEVSTACK-706 — publish (transfer skipped, v3 D13) — core + docs

| # | Done means | How | Status |
|---|---|---|---|
| 706.1 | Public in the tenstorrent org, OSPO review passed | | NOT RUN: Needs you (user deferred it) |
| 706.2 | A tagged release that `demo up` can fetch on a clean box | local tag; the forwarder installs from it locally; fetch from GitHub: Needs you (push) | PASS locally, fetch from GitHub NOT RUN: Needs you (push). Local tag `v2.1.0b1` = release commit `1e4a07f` (main 2e3d9d5 plus the built web UI; the wheel builds with the UI inside, `deploy/release.sh`); tt-cli's branch pins it (cli 3deb3b0) and the team's tt installs exactly it (`tt robotics --version` = 2.1.0b1 (1e4a07f)); the reference app on :8711 runs from it |
| 706.3 | README and `demo up` say HaMeR/MANO and VGGT are non-commercial | human | PASS: the README says HaMeR (MANO) and VGGT are non-commercial (main 8136eed), and `demo status` prints the licences line (`HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence`; lead `evidence/lead/core8-docs-pass.txt`) |
| 706.4 | No dependency on a private tt-model build | tt-model main d121c50 + tt-cohost since v2 upstream | PASS (v2 evidence/upstream); re-checked by core |

## Round 2 (2026-12-14): the user flow, as a new user (v3 D37-D42)

Each row is checked from a plain `bash -l` on this box with only the team's tt on PATH (until tt-cli is released) and no
`TT_ROBOTICS_*` variable, and in a real browser on the app at its default URL.

| # | Done means | How | Status |
|---|---|---|---|
| U1 | `tt robotics status`, `demo status` and `ui` name the current app (the release) with no environment variable; one app runs, on :8710; no legacy-home notice after the migration | human + tests (a foreign app on the port, a legacy home) | PENDING |
| U2 | A legacy `~/.tacit` is migrated safely (backup, only when idle) or the CLI prints the one command that does it; nothing deleted | tests + human on this box | PENDING |
| U3 | `serve MODEL` onto a taken chip or port refuses before anything starts, naming the holder and the freeing command; with nothing requested it picks a free chip and port and says so; `--dry-run` and `POST /serve` say the same | human on chip 3 + tests | PENDING |
| U4 | `tt robotics` with no arguments prints the first screen: what runs, the URL, an `ssh -L` line over SSH, three commands to try | human (over SSH and not) + tests | PENDING: built in onboard slice 1 (main cc010f6). Lead's pass from a fresh `bash -l`: the first screen in 0.5 s with what runs by chip and three commands to try, `--help` byte-identical, `--json` as CONTRACT 3; from a checkout the app reads "Not running" and so no `ssh -L` line until core's app detection lands (onboard slice 2 reruns with no variable) |
| U5 | `demo ingest VIDEO` and `demo run SKILL` work; every "Next:" line names a short form; the long forms still work | human + tests | PENDING: built in onboard slice 1 (main cc010f6): `demo ingest` and `demo run` with their help; onboard ran both and the long form on the release app (`evidence/onboard/U4-U5-human.md`); the plain-shell rerun follows core's one-home slice |
| U6 | The web UI's Serve dialog shows the preflight (the chip and port it will use, or the holder and the command that frees it) before Start; Models shows what to do when no chip is free | human, browser, light and dark | PENDING |
| U7 | Every user doc (`docs/robotics/`, README) works from a plain shell: no `TT_ROBOTICS_HOME`, the short verbs, one line on how to get `tt robotics` until tt-cli is released | docs re-run, qa walk | PENDING |
| U8 | Contract tests leave the tree clean; a checkout run leaves no `cache/` in the repository | `git status` after the suites | PENDING |
