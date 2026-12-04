# Testing Tacit v2 and its tt-cli integration

> This plan was written for release `v2.0.0b2`, when the project was still called Tacit (it is TT-Robotics now:
> `.orchestration/v2/DECISIONS.md` 43). It stays as written because the tt-cli pull requests it tests still say
> `tt tacit` and `tt launch tacit`, and the pinned release prints `tacit`. For a checkout of the renamed code, run
> the commands without tt as `tt-robotics ...` (`tacit ...` still works as a deprecated alias), and read
> `TACIT_*` as `TT_ROBOTICS_*` and `~/.tacit` as `~/.tt-robotics`.

A step-by-step plan for anyone checking Tacit v2 before the tt-cli pull requests merge: the commands to run,
in order, and what you should see at each step. Part A needs no hardware. Parts B to F need a Tenstorrent
box with four free Blackhole chips.

What is under test:

| Piece | Version |
|---|---|
| Tacit | `v2.0.0b2`, release commit `19d170e4e088d4170c7a650181e5c1cef5e4a7b1` (tag `v2.0.0b2`) |
| tt-cli | branch `jashan/tacit-integration`: `tt tacit` ([#140](https://github.com/tenstorrent/tt-cli/pull/140)), `tt launch tacit` ([#141](https://github.com/tenstorrent/tt-cli/pull/141), on #129), cohost-aware `tt serve` / `tt model ps` ([#139](https://github.com/tenstorrent/tt-cli/pull/139)), the tool install lock ([#138](https://github.com/tenstorrent/tt-cli/pull/138)) and the installer-test fix ([#137](https://github.com/tenstorrent/tt-cli/pull/137)), merged together for testing only |
| tt-model | tt-model-manager `main` d121c50 (cohost on [tt-cohost](https://github.com/jashansinghTT/tt-cohost)), the one #139 pins; tt installs it itself. Speech serves `jashansinghTT/cohost-speech-blackhole` r4 (Hub revision c9c8ebc) |

Mark each step pass or fail. A step's "Expect" line is the pass condition.

## Before you start

- A box with four free Blackhole chips (`ls /dev/tenstorrent` shows 0-3, `docker ps` shows no `tt-model-*`
  container), Ubuntu 22.04 or 24.04, Docker usable without sudo, and [uv](https://docs.astral.sh/uv/).
- About **150 GB free disk** for a first launch (model images, weights and caches; `df -h /`).
- A Hugging Face token: `hf auth login` once (or `HF_TOKEN` exported).
- **Do not run tt-cli's `test_update_refreshes_a_stale_cache_once` on a box with chips.** On `main` it runs the
  real tt-installer with firmware update on. The fix is [#137](https://github.com/tenstorrent/tt-cli/pull/137); until it
  merges, always add `-k "not refreshes_a_stale_cache_once"` to `uv run pytest` in tt-cli.

## Part A: automated suites (no hardware)

| # | Run | Expect |
|---|---|---|
| A1 | In a tt-cli checkout of each PR branch: `uv run pytest -k "not refreshes_a_stale_cache_once"` | All pass. On a shared box, two `test_serve_cmd.py` tests can fail because `/tmp/.env` belongs to another user; they fail the same way on `main` |
| A2 | In a Tacit checkout: `uv run pytest backend/tests` | 224 passed, 2 skipped (or close: optional packages add or skip a few) |
| A3 | `uv run --project sim pytest sim/tests` | about 170 passed; the GR00T live tests are skipped |
| A4 | `cd web && npm ci && npm run typecheck && npm run lint && npm test && npm run build` (Node 24) | all exit 0; 67 unit tests |
| A5 | `cd web && npx playwright install chromium && npx playwright test --project=smoke $(ls e2e/*.spec.ts \| grep -vE '/(flows\|screenshots\|learn\|exchange)\.spec\.ts$')` | the mock browser suite passes (119), with the accessibility checks in light and dark. The specs left out need the real stack |

## Part B: install and start

| # | Run | Expect |
|---|---|---|
| B1 | `uv tool install --force "git+https://github.com/tenstorrent/tt-cli@jashan/tacit-integration"` then `tt --version` | `tt 1.3.0b1` |
| B2 | `echo ${TT_TOOL_BIN_TT_MODEL:-unset}` | `unset`: tt installs the tt-model it pins (tt-model-manager `main` d121c50) on first use. If an earlier version of this plan had you export it for 4986b0f, `unset TT_TOOL_BIN_TT_MODEL`: Tacit 2.0.0b2 refuses that tt-model ("This tt-model cannot serve co-host groups") and the speech r4 image does not run on it |
| B3 | `tt launch list` | a `tacit` row: web service, "its own recipe (9 models, 4 chips)"; nothing is installed yet |
| B4 | `tt tacit status` | Tacit not installed; chips 0-3 free |
| B5 | `tt launch tacit --dry-run` | "tacit is not installed yet; `tt launch tacit` installs it, then picks a recipe." Nothing installs |
| B5a | Only on a box that pulled the speech group before 2026-12-01 (its r3): `tt model pull jashansinghTT/cohost-speech-blackhole --bundle` | `pulled`. tt-model serves the revision installed here; r3's manifest is from the older runtime, and tt-model `main` refuses it with `runtime key(s) ['profiles'] are not valid for kind cohost`. A box that never pulled it skips this |
| B6 | `tt launch tacit` and answer `y` | Installs Tacit `2.0.0b2 (19d170e)`, then one row per group: vision (chip 0, built on this box the first time), speech (chip 1), llm (chip 2), gr00t (chip 3, optional). Ends with the app address `http://127.0.0.1:8710`. A first run downloads and builds for 30-60 minutes; with warm caches it takes about 4.5 minutes. GR00T stays "booting": see Known issues |
| B7 | `tt launch tacit` again | "Tacit is already running at http://127.0.0.1:8710" within a few seconds; no container restarts |
| B8 | `tt model ps` and `tt tacit status` | vision, speech and llm healthy on chips 0, 1 and 2 (not stuck at "starting"); status `degraded` only because of GR00T |

## Part C: the web app

Open `http://127.0.0.1:8710` (from a laptop: `ssh -L 8710:localhost:8710 <user>@<box>`, or forward port 8710 in
your editor).

| # | Do | Expect |
|---|---|---|
| C1 | Look at the sidebar and switch the theme (header, right) | New skill, Skills, Lessons, Runs, Box, Settings; light, dark and system themes all read well |
| C2 | Box | each chip with temperature and clock; a row per model group with its exact `tt serve … --device-id N --port P` command |
| C3 | New skill → pick a sample, type the expert's name, tick consent → Start | the command preview reads `tt tacit skill ingest …`; processing shows a checklist and a live log, then the skill opens |
| C4 | Skill → Pipeline | every step (process, task, dataset, train, eval, export, deploy) is a panel with its exact `tt tacit …` command and a Copy button; Copy works over plain HTTP |
| C5 | Run Dataset, Train and Eval with the `quick` preset from their panels | live logs while they run; Train shows loss and simulated validation per seed; Eval shows success with a 95% interval for each split and the scripted expert on the same seeds |
| C6 | Runs | every job with its command, filters, and its log |
| C7 | Lessons → open a lesson | narration with captions, the steps rail, Ask the expert (text and voice), the quiz; Progress records a passed lesson |
| C8 | Skill → Audit, and Settings | the audit runs as a step panel; Settings shows General, Box, Data and About (with sample credits and notices) |

## Part D: the same pipeline from the CLI

| # | Run | Expect |
|---|---|---|
| D1 | `tt tacit setup` | MediaPipe models and two sample videos, checked by sha256 |
| D2 | `tt tacit skill ingest ~/.tacit/data/samples/vase.mp4 --title "Arrange stems in a vase" --expert "Test Expert" --consent` | a live checklist, then `Skill sk_… is ready` and its address; the skill appears in the UI |
| D3 | `tt tacit run sk_… --preset quick` | task check, dataset, train and eval as one run, each printing its command; ends with success rates and Wilson 95% intervals |
| D4 | The step by step version: `tt tacit task check sk_…`, `tt tacit dataset build sk_… --preset realistic`, `tt tacit train ds_… --preset realistic`, `tt tacit eval tr_… --skill sk_… --split test-id,test-ood --baseline scripted` | realistic preset: 1,000 demonstrations, 20k steps x 3 seeds, about 10-15 minutes on the CPU; the eval table shows each split with its interval and the paired difference against the scripted expert |
| D5 | `tt tacit export ds_… --format lerobot --out /tmp/ds` and `tt tacit export sk_… --format mcap --out /tmp/demo` | a validated LeRobot v3.0 dataset; the expert's demonstration as ROS 2 MCAP (no video) |
| D6 | `tt tacit deploy tr_… --soak 5m`, then `tt tacit deploy --stop` | the policy server on port 21031 passes its parity check; the soak reports 0 errors and latency p50/p99 |
| D7 | Add `--json` to any step above | stdout holds only JSON (`… --json \| jq .` works); progress goes to stderr |
| D8 | Compare D2's command with the Skill page and Runs | the UI shows the same `tt tacit …` command the CLI ran |

## Part E: safety and failure behaviour

| # | Run | Expect |
|---|---|---|
| E1 | Make a skill without consent (C3 with the box unticked), then export it | refused: nothing exported, and the message says how to record consent |
| E2 | `tt model stop jashansinghTT/cohost-speech-blackhole`, then `tt launch tacit -y` | only the speech group is served again; the others are reused |
| E3 | With the llm group stopped, run `python3 -m http.server 21020` and then `tt launch tacit` | refused in about a second, naming port 21020; nothing starts. Stop the dummy server, then `tt launch tacit -y` |
| E4 | `tt launch stop tacit --keep-models` | the app stops; the model groups keep serving |
| E5 | `tt launch stop tacit` | the app and the groups Tacit started stop; a group that was serving before Tacit started is left running |

## Part F: clean up

`tt launch stop tacit`, then `tt model ps` (empty, apart from anything you started yourself). Tacit's data stays in
`~/.tacit`; remove it to start fresh.

## Known issues (not failures of this test)

| Issue | What you see | Owner |
|---|---|---|
| GR00T N1.7's bundle does not finish starting on the box this was tested on (every revision tried, chips 0 and 3) | gr00t stays "booting"; `tacit status` is `degraded` (8 of 9 models); everything except the GR00T baseline works | the bundle's author |
| tt-model `main` cannot serve cohost bundles yet | step B2 is required until tt-model-manager #214 merges and tt-cli's pin moves | tt-model-manager |
| The gpt-oss-20b bundle's Docker healthcheck probes port 8000 | Docker calls the llm container "unhealthy"; `tt model ps` and Tacit probe the real port and show it healthy | the bundle |
| A skill written while the LLM was down keeps draft text | its page says it was written without the language model; re-running the write step fixes it | by design |
