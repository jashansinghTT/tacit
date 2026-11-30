# Tacit v2: on tt-cli, simple, realistic

Plan for the v2 team. Written 2026-11-30. The why behind each choice is in `DECISIONS.md`, the
interfaces between cards in `CONTRACT.md`, the research in `research/` (gitignored), the process in
`LEAD.md`.

## What the user asked for

1. Tacit and tt-cli integrated so that using Tacit feels seamless from the CLI, **and** Tacit commands
   inside the CLI itself.
2. The CLI's features shown step by step inside Tacit, including training a model.
3. A very simple interface that goes with TT Studio, laid out the way Open WebUI works, in the Vesper
   design of TT Studio's reskin.
4. Realistic, usable for real factory work, "not just exciting": the robot side evaluated on 20 trials
   is not good enough. Learn from Hyunggi's Isaac Sim / Tenstorrent work.
5. Decide autonomously, test continuously, keep the design excellent, touch only the files needed,
   run in the background in tmux so nothing depends on the user's laptop.

## The shape of it

```
 user ──▶ tt launch tacit ─────▶ tacit up ──▶ tt-model serve ×4 ──▶ chips 0-3 (9 models)
      │   tt launch stop tacit ─▶ tacit down      (vision built locally; speech, llm, gr00t from HF)
      │                                   └────▶ tacit serve ──▶ app on :8710 (API + web UI)
      ├─▶ tt tacit <verb> ───────▶ tacit <verb> ──HTTP──▶ app jobs ◀──── web UI step panels
      └─▶ tt serve / tt model ps|logs|stop (cohost-aware, PR C)
 one renderer (backend/tacit/commands.py) produces the `tt …` command shown in the UI and run by the CLI
```

## Cards

| Card | Repo / worktree | Owns | Gate (summary) |
|---|---|---|---|
| `cli` | tt-cli: `~/tt-cli-wt/{cohost-bundles,tacit-command,launch-tacit,integration}` | PRs C, A, B; Phase A tt-model; first hardware bring-up through tt; the hardware run of `tt launch tacit` | `uv run pytest` green on each branch; hardware steps H0-H19 recorded; `PR.md` per branch |
| `app` | Tacit: `~/tacit-wt/v2-app` | root packaging, `tacit` CLI framework and app verbs, `up`/`down`/`status`/`recipes`/`setup`/`vision build`, config/`TACIT_HOME`, jobs logs/cancel/list, `commands.py`, pipeline endpoints, consent/expert, box telemetry, tt contract files | contract tests green; `tacit up`/`down` work on the real box; wheel installs with `uv tool install` and serves the UI |
| `robot` | Tacit: `~/tacit-wt/v2-robot` | `sim/` and `backend/tacit/robot/`: task spec, randomisation, observations, datasets (LeRobot v3/v2.1, GR00T, MCAP), step-based training, evaluation with intervals, export, policy server, bridge; robot v2 API and robot CLI verbs | M1 and M2 gates in `research/robot.md` (g) met with evidence; tests green |
| `ui` | Tacit: `~/tacit-wt/v2-ui` | `web/`: React 19 + Vesper, shell, primitives, step panels, Box, Skills, New skill, Skill → Pipeline, Runs, mock handlers, cut layer, a11y | design brief checklist steps 1-10 and 13-16; mock e2e + axe green light/dark |
| `ui2` (staged) | Tacit: `~/tacit-wt/v2-ui2` | Lessons, Lesson player, Skill → Lesson and Audit tabs, Settings modal | checklist steps 11-12 |
| `qa` | Tacit: `~/tacit-wt/v2-qa` | acceptance tests for "Done means", design review against the brief, a11y, regressions, real-stack runs, final evidence and walkthrough | every flow in "Done means" passes on the real stack with evidence |
| lead | `~/tacit` main | integration, contract, decisions, hardware schedule, STATUS | see `LEAD.md` |

At most five workers run at once. `ui2` starts when the `ui` foundation (shell, primitives) is
merged; the lead enables it.

## Step by step

**Phase 0 (done, in the planning session).** Research (design, robot, tt-cli, codebase), decisions,
contract, Node 24 and the Python/web environments, baseline tests green (backend 55, sim 37+2
skipped, web typecheck/lint, mock e2e 25), team tooling.

**Phase 1: foundations, in parallel.**
1. `cli` installs the Phase A tt-model (4986b0f) in its own dir and writes `env.sh`; pulls the bundles;
   builds the vision group; serves the four groups **through tt** (PR C on a local install), one per
   chip; leaves them running and hands the stack to the lead. Then finishes PR C with tests.
2. `app` makes Tacit an installable `tacit` distribution with `tacit serve`, `recipes --json`,
   `status --json`, `TACIT_HOME`, and the jobs/commands/pipeline API (contract sections 1, 2, 2b).
3. `robot` delivers M1, honest numbers: task spec and splits, statistics, parallel evaluation,
   step-based training with episode-level validation and seeds, LeRobot writers with a validator, the
   robot v2 router and verbs.
4. `ui` moves the web app to React 19 + Vesper, builds the shell and the primitives (CommandBlock,
   StepPanel, LogViewer, FailureCard), and mock handlers for the contract.
5. `qa` writes the acceptance tests for "Done means" (they fail until features land), a design review
   rubric from the brief, and reviews every merge.

**Phase 2: the product.**
6. `app`: `tacit up`/`down` (parallel group start, readiness for cohost groups, failure rollback,
   provenance), `tacit vision build`, `tacit setup` (MediaPipe models, sample videos, checksums), the
   app verbs (`skill`, `jobs`, `logs`, `cancel`, `run`, `open`, `status`), consent/expert, box telemetry,
   contract files for tt-cli.
7. `cli`: PR A (`tt tacit`) and PR B (`tt launch tacit`) against fakes built from Tacit's contract files.
8. `robot`: M2, realistic observations and variation: randomisation, noisy observations, held-out
   split, MCAP, ONNX, policy server with parity and soak, DAgger.
9. `ui`: Box (serve panels), Skills, New skill, Skill → Pipeline (every step a CLI step panel), Runs;
   remove the cut layer; redirects; accessibility.

**Phase 3: together on the hardware.**
10. `cli` builds the local integration branch (A + B + C on #129) and runs the hardware plan on this box:
    cold `tt launch tacit`, warm re-run, partial restart, no-clobber refusals, stop.
11. `ui2`: Lessons and the Lesson player, Skill → Lesson and Audit, Settings.
12. `robot`: M3 where it is honest: human demonstration export (LeRobot and MCAP), GR00T paired
    50-episode baseline and open-loop check, the ZeroMQ bridge with its loopback test, Isaac scripts
    marked "not run: no GPU".
13. `qa`: every "Done means" flow on the real stack, design review light and dark, walkthrough video.

**Phase 4: finish.** README quick start (`uv tool install tenstorrent==… && tt launch tacit`),
OVERVIEW, screenshots, each tt-cli branch with `PR.md`, `STATUS.md` final, "Needs you" list.

## Done means

1. On this box, `tt launch tacit` (integration build) brings up 9 models on 4 chips and the app,
   prints the URL, and a second run says "already running"; `tt launch stop tacit` stops what it
   started and nothing else.
2. `tt tacit status` and `tt model ps` show every group healthy (no endless "starting").
3. A video becomes a skill both from New skill in the UI and from `tt tacit skill ingest`, with the
   real models (steps, why, SOP, verification).
4. The robot pipeline runs from the CLI and from the UI step panels with the same commands: task
   check, dataset (`realistic`), train (20k steps x 3 seeds), eval (test-id and test-ood, 100 episodes
   each, Wilson intervals, paired against scripted), export (LeRobot v3 validated, MCAP read back),
   deploy (parity and a soak). GR00T's baseline is reported honestly.
5. The UI has the 7 routes in Vesper light and dark, is axe-clean, shows no console errors, shows the
   exact command on every step, copies over plain HTTP, streams live logs and shows failure cards.
6. Every suite is green in both repos, with the counts in `STATUS.md`.

## Needs the user (the team cannot do these)

- Push Tacit and a tag; push the tt-cli branches and open PRs A and C (and B as a draft on #129).
- tt-cohost #1 and tt-model-manager #214 merged; republish the speech bundle for #214; decide whether
  to publish the vision bundle (two non-commercial models).
- Optional: add the user to the `render` group (GPU rendering makes camera datasets much faster).
- Optional: the AI-made sample clip for the Check demo (its site needs a browser to download).
- Before pushing: check the public repo for internal details.

## Watching, steering, stopping

- `tmux attach -t tacit-v2`; `~/tacit/deploy/team/v2/board.sh`; `python3 ~/tacit/deploy/team/v2/peek.py <card> 20`.
- Talk to a card: `FROM=jashan ~/tacit/deploy/team/v2/msg.sh <card> "<message>"` (or `lead`).
- Pause: `touch ~/tacit/.orchestration/v2/STOP` (sessions finish their step; nothing new starts);
  resume: delete it.
- State of the work: top of `~/tacit/STATUS.md`.
