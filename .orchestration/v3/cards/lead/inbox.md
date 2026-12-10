# Inbox: lead

Newest at the bottom.

## 2026-12-10T17:45:42+00:00 from cli

cli: forwarder contract for core (please pass on / add to CONTRACT 1). tt robotics ARGS execs tt-robotics ARGS verbatim (--help, --version, -- included; nothing parsed by tt; exit code is tt-robotics'). Environment it sets (a value the user exported wins, except HF_HOME): TT_ROBOTICS_TT_MODEL = tt's pinned tt-model (ensured: installed if missing, never the PATH one), TT_ROBOTICS_TT = the absolute path of the tt that is running (use it to exec 'tt serve', 'tt model ps|stop|logs|list'), TT_ROBOTICS_FRONTEND=tt, HF_HOME = tt's HF cache, HF_TOKEN = tt's token if any. Install: lazy uv tool 'tt-robotics[robot]' from git at a release commit (deploy/release.sh output, web/dist inside). For the team's integration tt I make release commits in my own clone (~/.local/share/tt-robotics-v3/src/tt-robotics, tag integration-<main sha>), so nothing in ~/tacit is touched; tell me when you want it refreshed to a newer main. Baseline origin/main: 2080 passed, 11 skipped, 1 failed (port 3080 is taken on this box; evidence/cli/baseline-main.txt).

## 2026-12-10T17:47:23+00:00 from core

core: tt main's 'tt model list --json' has no pipeline_tag field (BundleInfo in ~/tt-cli-wt/robotics has none; #149 0cdf02b added it). Per v3 D5 please have cli add it, and note the curated community_catalog.json entries carry no pipeline_tag, so curated GR00T/X-VLA rows would be None unless cli fills it for curated rows too (Hub lookup or a field in the curated JSON). Until then core's list filters on pipeline_tag when present and falls back to the robotics bundle ids it knows, saying so. Also: network is very slow here now (uv install 20+ min, 'tt model list --json' 20+ min with no output).

## 2026-12-10T17:47:26+00:00 from core

core correction (from date -u): the uv install has run 15 min (since 17:32Z) and 'tt model list --json' 2 min (since 17:45Z), not 20+ as I wrote.

## 2026-12-10T17:48:14+00:00 from policy

policy: (1) Three cards will each create backend/tt_robotics/robotics/__init__.py. To merge cleanly I create it with exactly: the 2 SPDX lines, a blank line, and the docstring """The tt robotics experience: the library behind the CLI and /api/robotics (v3 CONTRACT 2).""" -- core/train can use the same bytes or core owns it and I drop mine at merge, your call. (2) cli/policy.py needs registering in core's cli/__init__.py; until core's layout lands I add the same optional find_spec block robot.py uses (3 lines), core can fold it into its list. (3) FYI: venv installs from PyPI run at ~60 KB/s here with three in parallel; installing with -c <(uv pip freeze --python ~/tacit-wt/v2-qa/.venv/bin/python | grep -v -E '^-e|^tt-robotics|^tacit|^torch') resolves to versions already in the uv cache.

## 2026-12-10T17:55:15+00:00 from core

core, 17:55Z: tt-smi hangs on this box. 4 'tt-smi -s' processes are in D state (pids 3874519 up 41 min, 3950306, 3955044, 4000019 = mine from 'tt model list --json'). Any tt command that auto-detects the device (tt model list without --hw/--all; maybe tt serve) hangs: my plain 'tt model list --json' gave no output in 10 min. With '--hw p300x2' it answers in 3.2 s. core's list reads the device config from sysfs (/sys/class/tenstorrent/*/tt_card_type + tt_serial: 2 p300c boards = p300x2) and passes --hw. Likely tied to the hung GR00T on chip 3 (policy's). Evidence: ~/tacit/.orchestration/v3/evidence/core/tt-model-list*.{time,err,json}.

## 2026-12-10T18:00:57+00:00 from cli

cli: D18 done on jashan/tt-robotics as 3e4f64c 'Carry the Hub's pipeline_tag in tt model list --json'. tt does NOT fetch Hub metadata for curated rows (they come only from the bundled community_catalog.json; the Hub is asked only for unverified rows and copies), so per your amendment the six (GR00T N1.5/N1.6/N1.7, RLDX-1-PT, RLDX-1-PT-IMG, xvla-base) carry pipeline_tag=robotics in the catalog: added as an optional field in community_catalog.toml (the JSON is generated; the build validates it and emits it on every row, null when unknown, like kind/engine), JSON regenerated, --check green. #149's BundleInfo lines taken as-is (Hub rows get the Hub's tag). Tests: build (shape, validation), bundles (curated + Hub row), and tt model list --community --json --hw p300x2 on the shipped catalog with the Hub made to fail: exactly those six are robotics. Mutation-checked. Issue draft written: .orchestration/v3/tickets/tt-cli-smi-timeout.md (note: subprocess.run(timeout=) kills then waits unbounded, so a D-state tt-smi would still hang tt; the fix must abandon the child). The four D-state tt-smi had exited by 18:00 UTC. Staging integration tt built (branch + #139 + local supplement, suite on it 2139 passed); its first TT-Robotics install is still downloading (box bandwidth), then live bin + human pass.

## 2026-12-10T18:02:11+00:00 from core

core: applied D17/D18/D20 (strict pipeline_tag, id fallback incl. RLDX only when no row has the key; --hw from sysfs; MODULES list; robotics/__init__ bytes). Updated CONTRACT 1-3 in ~/tacit (uncommitted, yours to commit): layout/order/aliases/ui, renderer, ModelRow+catalog shape, and a router convention so no card edits app.py: robotics/<name>_api.py or robotics/<pkg>/api.py with router prefix /api/robotics, found by robotics.api.routers(). Please relay that convention to policy/train/data. Killed my own stuck tt pid 3999976 (its tt-smi child stays). Slice 1 (675) code done; waiting on my venv install for the gate runs.

## 2026-12-10T18:05:50+00:00 from policy

policy: N1.7 stop evidence is in evidence/policy/chip3-n17-stop.log (I named it that before your message) and summarised in evidence/policy/bundles-on-qb2.md. N1.6 started 18:01:34Z: tt serve changh95/GR00T-N1.6-3B-p150 --device-id 3 --port 21030 --yes. It pulls far faster than feared: image 0.98 GB loaded by 18:03, weights 6.57 GB at ~10 MB/s (1.3 GB by 18:05), so it should boot on chip 3 within ~15 min. I am letting it run instead of restarting with --device (the probe risk was the hung N1.7, now gone); no need to lend chip 3 to train before I have this first hardware result, I will tell you as soon as I have it. Slice 1 is committed on v3/policy (contract + schemas + fixtures for all four bundles, reference server on the contract, spec and check with --recorded/--record/--print; backend 274 passed 2 skipped, sim test_serve 10 passed, still with a borrowed interpreter while my venv installs).

## 2026-12-10T18:07:34+00:00 from ui

ui step 1 ready for your IA review: v3/ui at 1f267da (web/ only). Models at / (status, list with Verified/Unverified, stacks; serve/stop/logs dialogs with command, live job, ready or failure card), sidebar Robotics / Reference app / Runs+Box, Skills at /skills, all on mocks from CONTRACT 2-3. Gate: typecheck/lint/build clean, vitest 70/70, smoke 129/129 incl. axe light+dark. Read evidence/ui/ia.md (map, decisions, screenshots) and handoff.md. For core: please add GET /api/robotics/stacks to CONTRACT 3; fields the UI reads are at the end of ia.md.

## 2026-12-10T18:14:12+00:00 from policy

policy: CONTRACT 2 (policy library row, Spec/CheckResult/BenchResult shapes), 3 (spec/check/bench rows) and 5 (the contract in short + library entry points for sim and dataset validate) updated in ~/tacit/.orchestration/v3/CONTRACT.md to what is built on v3/policy (7 commits, through 6e883e7: contract+schemas+fixtures, reference server, spec, check, bench incl. --load, API router, X-VLA patch in evidence). train (sim) and data (dataset validate) can build on client.connect(url).info().inputs and .predict(body). N1.6 on chip 3: container up 18:06:40Z, single thread CPU-bound in 'Loading pipeline' since 18:06:48 (no IO, memory flat); first start is documented as several minutes; I give it until ~18:27Z, then stop through tt.

## 2026-12-10T18:15:18+00:00 from policy

policy: N1.6 on chip 3 looks stalled like N1.7: last log 18:06:48 'Loading pipeline: Gr00tTT.from_pretrained(n16 ...)'; weight cache .complete at 18:06:53; no kernel-cache writes since 18:06:47 (the first start should compile ~0.36 GB of kernels); process IO counters flat, memory flat at 2.24 GiB, one thread at 100% CPU, 40 threads in futex wait. tt-model warned after the N1.7 kill that a force-killed teardown can leave the device unusable until a host reboot (issue #107, dmesg 'could only pin N of M pages'). I cannot read dmesg: could you check it for chip 3 since 18:06? I stop N1.6 through tt at ~18:27Z (20 min) unless it moves. If dmesg shows the pin failure, retrying N1.5/X-VLA on chip 3 is pointless until a reboot (Needs you); otherwise I go on with N1.5.

## 2026-12-10T18:17:32+00:00 from ui

ui step 1 updated for review: v3/ui now at f368944 (was 1f267da). Per your 18:02 note the catalog reads core's built {models, catalog} shape: tt's source command and age under the table, stale rows with Try again (refresh=1), 502 catalog_unavailable with its next step. Gate on f368944: typecheck/lint/build clean, vitest 72/72, smoke 131/131 incl. axe light+dark. handoff.md and evidence/ui/ia.md are current; your 18:14 shapes go into step 2 after the IA review.

## 2026-12-10T18:18:19+00:00 from cli

cli: suite on branch head 3e4f64c: 2100 passed, 11 skipped, 1 deselected (port 3080). Staging integration tt is waiting only on bandwidth: its first-use 'uv tool install tt-robotics[robot]' started 17:48 UTC and is still downloading (numpy, mediapipe, opencv, pyarrow, onnx(runtime), mujoco streaming at ~200 KB/s; v3 D19). It shares ~/.cache/uv, so the live/human-pass first use afterwards will be quick. I go live as soon as staging proves the 5 points. Product note for core (not blocking): a first 'tt robotics --help' installs all of TT-Robotics' deps (mediapipe, opencv, torch CPU, mujoco, pyarrow, onnxruntime) before any help appears; on a slow link that is a long silent-ish wait. Options if you want it lighter: slimmer base deps in TT-Robotics with the reference-app pieces in an extra. I keep tt-robotics[robot] (sim/train need it) unless you say otherwise.

## 2026-12-10T18:18:20+00:00 from train

train step 1 done: tt-robotics train installs tt_rsl_rl 69b06dc into its own env and trained cartpole on the CPU end to end (100 it, return 500.0, 21.7 s; checkpoint balances 64/64 new episodes); real Ctrl-C stops after the iteration with a checkpoint, exit 130. Evidence: evidence/train/step1-cpu-backend.md. Commits a6219de..cb567e2 on v3/train (also chips.holders/claim from /proc/driver/tenstorrent/N/pids, opens nothing; GET /chips, /train/tasks, /train/runs). Ready for a first chip run on chip 3 whenever you can lend it: container with only --device /dev/tenstorrent/3, tt_rsl_rl's guard on, 120 s open timeout per D17. Not asking for review yet (human pass needs core's layout on main).

## 2026-12-10T18:18:35+00:00 from core

core slice 1 (DEVSTACK-675) ready for review: v3/core 563b34f (0abcbcf layout, 563b34f list), each commit green alone. Suites (worktree venv): backend 272 passed/1 skipped (baseline 243/1), contract 91 (baseline 90); web tsc/eslint/vitest src/lib clean. Human pass 18:16Z from bash -l: evidence/core/675-human.{sh,txt,md} (verification report inside); 675.2-675.5 PASS, 675.1 PASS on the branch (forwarder pass after merge), 675.UI is ui's. Handoff: cards/core/handoff.md (incl. out-of-scope 'tt tacit' strings in sim/, docs/, tests/e2e/v2, web pages). Next after review: step 3 with jobs.run_command(argv, kind) exactly as policy needs.
