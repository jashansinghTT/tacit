# docs card: every walkthrough run on this box (DEVSTACK-687 and the docs rows of 679, 680, 684, 685, 686)

Written by the docs card on 2026-12-10. All times UTC from `date -u`. Box: QuietBox 2 (four Blackhole p300c chips,
ids 0-3), the team's tt (`~/.local/share/tt-robotics-v3/bin/tt`, tt 1.3.1).

## How the runs were made

- Each step is in a script next to this file (`w*.sh`), run with `bash -l script.sh > script.txt 2>&1`: a fresh login
  shell, `source ~/tacit/.orchestration/v3/env.sh`, then only the commands the walkthrough shows, through
  `tt robotics …` (the forwarder), each step stamped with `date -u` and its exit code.
- A fresh TT-Robotics home, `TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/docs-home`, so the runs see what a new
  user sees (this box's v2 `~/.tacit` would otherwise add a one-line notice). The walkthroughs show that home as the
  default `~/.tt-robotics`; nothing else in the quoted output is changed except where marked `…` (lines cut) and
  long lines unwrapped.
- Builds: the first runs (21:37-21:48Z) used the team's tt with TT-Robotics `integration-ca88326` (data slice 1) for
  w1-read, w1-obs, w2, w3, w4; at 21:48Z I found it older than main and the lead refreshed it (21:50Z: 60ae15d,
  release c40d39c; 21:56Z: main 2edb86c, release 97113de). The final pass (`pass/`, below) ran everything again on
  97113de.
- Chips: nothing here served, stopped or deployed a model. Served models were only read (X-VLA on chip 3, :20000,
  the lead's; the reference stack on chips 0-2, core's): `/health`, `/info`, `/predict` from spec/check/bench and
  dataset validate, after train's window ended (21:55Z) for the bench. Training, playback and datasets ran on the CPU.
- train.md's `--take-chips` and the blocked restore finished by `train --restore` are quoted from train's window
  (`evidence/train/680.3-take-chips-two-1.txt`, `-four.txt`, `-restore.txt`, 21:05-21:40Z), with the home shown as
  `~/.tt-robotics`, the backtrace cut and `tt-robotics` hints in the `tt robotics` form the forwarder prints.
- Quoted from other cards' recorded runs, because they serve, stop or deploy (lead 21:36Z: "never run up/down/stop
  yourself: quote core's cold-cycle"): the stops in run.md and stacks.md, `serve --stack reference` and the
  fault-injected stack (core `evidence/core/cold-cycle.txt`, 20:45-21:01Z), `demo up`/`down` (same), the chip-3
  training run and its refusal card (train `evidence/train/680.2-680.4-chip-run-and-ctrl-c.md`, `680-human.txt`),
  the co-host member stop refusal (core `677-human.txt`), the `--load` bench (policy `bench-xvla-load.json`, rendered
  with the CLI's own printer: `w1-bench-load-rendered.txt`).
- The single-model serve and stop are mine: in the lead's chip-3 slot (lead 22:16Z), announced to core, train, ui,
  qa and the lead before and after, `w8-serve-stop.sh` ran from `bash -l` through the team's tt (97113de):
  `tt robotics stop xvla-base-p150` at 22:16:30Z (clean shutdown 2.3 s; `status` then said `Free chips: 3`),
  `tt robotics serve changh95/xvla-base-p150 --device-id 3 --port 20000` at 22:16:34Z (Ready in 19.7 s, the
  robotics next steps printed), `status` and `check` (client 118 ms). X-VLA was back on :20000 at 22:16:55Z.

## The final pass

`walkthroughs-pass.sh` ran every script again at 22:01:14-22:05:25Z, each in its own `env -i … bash -l`, through the
team's tt (tt-robotics 2.0.0b2, release 97113de = main 2edb86c). Output: `pass/<script>.txt`, summary `pass/summary.txt`.
Compared with the first runs with numbers masked, the only differences are column widths, the build hash and the
one-time MuJoCo install line: the wording the walkthroughs quote is what this build prints. `w7-ui.sh` (22:05:42Z)
ran `ui` and `demo down --keep-models` in the docs home on the docs port 8770.

| Script | Walkthrough | Steps (exit codes) | What it shows |
|---|---|---|---|
| w1-read | first-steps 1, 3, 4 | 11 (all 0) | list (17 rows), list --cached (9), list --json, status, spec (default, by name, by URL --json), check (demo, --print, --record + spec --recorded) |
| w1-obs | first-steps 4 | 4 (0 0 1 0) | your own observation passes; a wrong one fails by field (`images.image3 missing camera`, `state.state wrong state width; expected 8; got 7`), nothing sent, exit 1 |
| w1-serve-dry | first-steps 2 | 4 (all 0) | `serve --dry-run` is tt's plan; docker unchanged before/after |
| w1-bench | first-steps 5, bench.md | 4 (all 0) | quiet benches at 21:54-21:55Z (load 3.7-6.1): p50 113-120 ms, 6.76 chunks/s, at 10 Hz 2 stale, 9.53 Hz blocking; the pass at 22:01Z (load 14-17): p50 170 ms |
| w2-run-read | run.md | 6 (0 0 0 0 0 1) | status, status --json, logs --tail (a model, a co-host member), logs --json, an unknown name (card, exit 1) |
| w3-stacks-read | stacks.md | 3 (all 0) | status --stack reference / policy-perception, --json instances |
| w3b-stack-dry-run | stacks.md | 5 (0 0 0 2 0) | serve --stack --dry-run reuses both, starts nothing; `--port` with `--stack` exit 2; docker unchanged |
| w4-demo-read | demo.md | 4 (all 0) | demo status, open, recipes, --help in the demo stack's home (read-only) |
| w5-datasets | datasets.md, finetune.md | 12 (1 1 0 0 0 0 0 0 0 0 7 0) | svla_so101 misfit (5 fields) against the served X-VLA; droid_sample vs N1.7 (2 cameras, suggested --map, then fits); convert to MCAP and back to LeRobot v2.1, both fit; svla to MCAP (50 episodes, 11,939 frames, 16 s); finetune --list, exit 7 card, the job JSON |
| w6-train-sim | train.md | 2 (all 0) | train --list; cartpole on the CPU to return 500 (first run in a fresh home: `w6-train-sim-first-install.txt`, tt_rsl_rl fetched and installed by the command, 20.3 s) |
| w6b-sim | train.md, sim.md | 6 (2 0 0 0 1 0) | --chips with the CPU backend exit 2; the run directory; sim --checkpoint 64/64 with an MP4; --json; sim --env with no server (card after 30 s, exit 1); tracking12 --json job |
| w6c-bridge | sim.md | 2 (all 0) | tt_rsl_rl's env server on loopback (127.0.0.1:21059, CPU): sim --env answers (2048 envs, 1.7 ms round trip), train --env 10 iterations |
| w8-serve-stop | first-steps 2, run.md | 7 (all 0) | stop X-VLA (chip 3 free), serve it again (ready in 19.7 s, next steps), status, check, its boot log |
| w9-sim-model | sim.md | 7 (all 0) + X-VLA 7 | reference server (CPU, :21060, a Robot Lab best.pt): spec, check (PCC 1.0), `sim URL` smoke test (540/540 steps, 108 queries, 0 holds, MP4), `--task-check --episodes 2` (2/2 done), `--json` (smoke_test true, check null); `sim xvla-base-p150` refused, exit 7, nothing sent. First at 22:23:59Z on main's build (5fc1afc) through the forwarder's environment (`tt-main.sh`), again at 22:29:37Z through the team's tt (d2c3517) without the X-VLA step (ui's chip-3 window): `pass/w9-sim-model-team-tt.txt` |
| w10-ui-checkout | demo.md | 4 (2 0 0 0) | `ui` from a checkout without a web build says so (core 2e4c47f), then `demo down --keep-models` |
| w11-train-restore-none | train.md | 1 (0) | `train --restore` with no record: "Nothing to restore", docker unchanged (team tt d2c3517) |
| w7-ui | demo.md | 6 (all 0) | ui starts the app on :8770 and prints the address; ui --json says already running; demo open; demo down --keep-models stops only it; nothing on :8770 after |

## Definition of done, docs rows

| Row | Done means | Result |
|---|---|---|
| 687.1 | A first-time user completes the first walkthrough without help | Written and run here (first-steps.md: w1-read, w1-obs, w1-serve-dry, w1-bench, pass/). qa follows it on the box: PENDING (qa). |
| 687.2 | Every shipped command has `--help` and a walkthrough, and they agree | PASS: `backend/tests/test_docs_help.py` (26 tests): one reference section per command (list, serve, status, stop, logs, train, spec, check, bench, sim, dataset validate/convert, finetune, demo up/down/status/open/setup/serve/recipes/vision build, ui) quoting its help and listing exactly its options; every `tt robotics …` line in the docs real; the app's own `demo` verbs named with their help; checked that a bad flag and a bad verb fail it. |
| 687.3 | Contribution guide, linked from this README and the tt-cli README | In this repository: CONTRIBUTING.md (which repository, where each command's code lives, adding a policy on the contract), linked from README twice. tt-cli README: the cli card's branch. Publishing: Needs the user (push). |
| 687.4 | Blog draft ready for review | `docs/robotics/blog-draft.md`, numbers from this box's evidence; review: the user. |
| 684.5 | A walkthrough explains bench's output | PASS: bench.md, every line of a real run, the control-rate formula worked through with its numbers, --load (policy's recorded run), repeatability. |
| 680.6 | A walkthrough covers one task from start to checkpoint | PASS: train.md, cartpole from `train --list` to `model_99.pt` on the CPU in a fresh home (the first run installs tt_rsl_rl), the chip run (train's recording), and playback. |
| 685.4 | A walkthrough covers both simulators | PASS: sim.md, a served policy in the MuJoCo closed loop (the CPU reference server: smoke test, then the task check 2/2; X-VLA refused, exit 7), checkpoint playback (run here), and Isaac Sim over the env bridge (runbook; the bridge run on loopback here; Isaac itself NOT RUN: no NVIDIA GPU). |
| 686.4 | A walkthrough from data preparation to serving (as far as it runs) | PASS as far as it runs: datasets.md (validate against a served policy and a recorded spec, --map, convert both ways) and finetune.md (exit 7, what a job needs, what to do meanwhile), with the path back to serving and check. |
| 679.4 | A new person starts and stops the reference app from the docs alone | demo.md written from core's cold-cycle runs; qa walks it (cold, chips 0-2): PENDING (qa). |
| 679.6 (docs part) | No product doc names removed scripts or one user's paths | docs/SPEC.md (~/tt-robotics/data, deploy/stack.sh, systemd, watchdog), docs/OVERVIEW.md and docs/DEMO.md (`tt launch tacit`, `tt tacit …`, `tt-robotics up`): fixed. models/cohost-vision/{README.md,tt-model.yaml} and showreel/: core (qa F10). |
| 706.3 (README part) | README says HaMeR/MANO and VGGT are non-commercial | README's reference-app section names them; demo.md too. |
