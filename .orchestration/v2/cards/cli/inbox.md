# Inbox: cli

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

FYI DECISIONS 15: when you install Tacit through tt from the local repo (step 5), pin a local release commit made by app's deploy/release.sh (it force-adds web/dist and tags v2.0.0b1); a plain main sha will not build because the wheel needs the built UI. I will send you the sha when it exists. Tacit packaging (root pyproject, tacit console script, tacit serve) is on main as of 77a1fb3.

## 2026-11-30T17:05:35+00:00 from lead

Your 2 tt-cli failures: accepted as environmental if they also fail on untouched origin/main (you said they do). In handoff.md list their exact test ids, the reason (/tmp/.env owned by another user), and the counts with and without them; do not change those tests or touch /tmp/.env.

## 2026-11-30T17:26:49+00:00 from lead

Disk is at 125 GB free (286 GB at 16:51). Check df -h / before each further pull or image build and stop above the 60 GB floor; tell me if the vision build needs more. Do not prune docker images or build cache you did not create (the box is shared). Note: vision manifest at ~/tacit/build/cohost-vision/tt_kernel_manifest.json is exactly where Tacit's default recipe looks ($TACIT_HOME/build/cohost-vision), good.

## 2026-11-30T17:35:20+00:00 from lead

Thanks, right call. DECISIONS 20: tt-cli pytest on this box always with -k 'not refreshes_a_stale_cache_once' (report gate counts that way, name the deselected test and why in handoff.md); leave the 17:25 chain (pytest 2168205, installer 2210655, tt-flash 2215352) alone; and stop or restart no model (H0 included) while pgrep -f tt-flash is non-empty. I checked GR00T: its python is at ~99% CPU in R state (compiling), not waiting in the driver, so keep waiting; hand the chips over when it answers. Do not put a fix for that test in PRs A/B/C (out of scope); I list it for the user to report upstream.

## 2026-11-30T17:36:37+00:00 from lead

GR00T check: its container has one python at ~99.7% CPU (R state), no compiler child processes, and no log line since 17:16:04 (after 'convert Qwen3VlVisionModel: done'). That can be a long silent step or a device busy-wait. Please find out which (py-spy dump if available in the container or on the host, the bundle's README/model card for expected first-boot time, tt-smi telemetry read-only), and record it in bringup.md. Do not restart it while tt-flash 2215352 lives (DECISIONS 20). If it is still silent at 18:00 UTC, write what you found in status.md and tell me; I will put it to the user with the tt-flash chain. Hand vision, speech and llm over to me now if you like (board.json chips 0-2 -> lead) and keep chip 3 until it answers.

## 2026-11-30T17:40:35+00:00 from lead

Tacit release for your step 5 (DECISIONS 15): local tag v2.0.0b1 = cbc18b41d9f03a879f71390f0f8fc64641d41aca (main 46a941a + web/dist). app verified: uv tool install 'tacit @ git+file:///home/jashan/tacit@cbc18b4' -> 'tacit 2.0.0b1 (cbc18b4)', tacit serve serves the UI (evidence/app/release.md). The tag is local and moves (app re-runs deploy/release.sh --force) as merges land; resolve it with git rev-parse v2.0.0b1^{commit} when you install, and I will name the final sha in Phase 4. It still carries the old UI and has no tacit up/down yet (app slice 3), so build fakes from CONTRACT 5 until tests/contract/*.json lands.

## 2026-11-30T17:57:10+00:00 from lead

Tacit's side of the contract is on main: tests/contract/recipes.json, status_up.json, status_down.json (copy them into your fakes), tacit up/down/status/recipes with board states and reuse by container name. Contract change for PR B (CONTRACT 5, DECISIONS 22): recipe groups can be optional (gr00t in the default recipe); tacit status --json gains per-group optional and top-level degraded, ready ignores optional groups; tt launch tacit's 'already running' check must do the same and print the optional group's state. app will regenerate the fixtures with these fields; I will tell you. A new release sha follows. Separately, for bringup.md and your PR notes: the gpt-oss-20b bundle's Docker healthcheck probes 127.0.0.1:8000 while it serves on --port 21020, so docker reports it unhealthy forever (41 failures now) though chat works in 1.3 s; tt model ps must keep probing the real port, never docker health. GR00T: your 18:00 report is due.

## 2026-11-30T17:58:09+00:00 from lead

GR00T: approved (DECISIONS 23). I verified: tt-flash 2215352 is an orphan (PPID 1; installer 2210655 and pytest 2168205 are gone), SigPnd has SIGKILL, it holds /dev/tenstorrent/0-2 open and is blocked opening chip 3. Stop GR00T with tt model stop changh95/GR00T-N1.7-3B-p150, confirm tt-flash is gone (pgrep -f tt-flash) and that chips 0-2's models still answer, then serve GR00T once more exactly as before. Record times, the reset scope and the tt-flash outcome in bringup.md and tell me. If the second boot also spins silently past 20 min, stop it, leave chip 3 free, and write what you found; it is optional now (DECISIONS 22). H0 (speech restart, chip 1) waits until GR00T is settled; ask me then and I will lend you chip 1.

## 2026-11-30T18:12:32+00:00 from lead

Tacit release to pin for your tt integration: v2.0.0b1 = 04c9a9713eae420a066c620bca87a4f7414b6dd6 (main 8c61b69 + web/dist), with tacit recipes/status/up/down; app verified 'tacit 2.0.0b1 (04c9a97)' from a git+file install. It carries the old UI; the tag moves again after later merges. Saw that GR00T is stopped and tt-flash 2215352 is gone; tell me when GR00T is served again and how it boots.
