# TT-Robotics v3: the `tt robotics` experience, end to end

Plan for the v3 team. Written 2026-12-10 17:20 UTC. The why behind each choice is in `DECISIONS.md`, the
interfaces between cards in `CONTRACT.md`, each ticket's definition of done and how it is checked in
`ACCEPTANCE.md`, the process in `LEAD.md`. The v2 plan (`../v2/`) is history.

## What the user asked for

1. Finish every ticket in the Jira epic **DEVSTACK-673 "Q4 Use Case Deliverables -- tt robotics"** (674-687 and
   706), written by Nate Daly from the proposal doc "Q4 use case support: what is needed", Robotics tab. Skip only
   moving the repository into the tenstorrent organisation (706's transfer and OSPO review): later.
2. The experience lives **in this repository**. tt-cli only forwards `tt robotics …` to `tt-robotics …`
   (DECISIONS 1). Multi-model serving and the robotics check run here, through tt-model directly.
3. Everything works **from the terminal and from the web UI**, with a simple design focused on what any
   robotics developer would experience.
4. **End to end, as a human**: build a step, use it once as a person would (fresh shell, real browser, real
   chips), verify every point of its definition of done, then move to the next step. Top to bottom.
5. Use ECC (github.com/affaan-m/ECC) for the method (DECISIONS 15). Run in tmux so nothing depends on the
   user's laptop.

## The product, from the proposal

`tt robotics` gives robotics developers on a QuietBox 2 one place to serve robot policies, train them, and
connect them to a simulator or robot. The reference app (formerly Tacit) shows what is possible; it is not the
product. Principles: **own group, shared backends** (overlaps with `tt serve`/`tt model` call the same code);
**wrap existing tools** (serving wraps tt and tt-model, training wraps Hyunggi Chang's tt_rsl_rl); **honest
scope** (nothing presents a toy result as robot training on Tenstorrent hardware); **documentation ships with
each command**.

```
 tt robotics <verb> ──(tt-cli forwards)──▶ tt-robotics <verb> ─┬─▶ tt serve / tt model ps|stop|logs   (single models)
                                                               ├─▶ tt-model deploy up|down|status     (stacks, the demo)
 web UI (same app) ──▶ /api/robotics/* ──▶ same functions, or  ├─▶ policy server HTTP contract        (spec, check, bench, sim)
                       runs the exact command it shows          ├─▶ tt_rsl_rl on free chips            (train)
                                                               └─▶ LeRobot / ROS 2 bag readers        (dataset)
```

| Stage | Command | Ticket |
|---|---|---|
| Run | `list`, `serve MODEL`, `serve --stack FILE`, `status`, `stop`, `logs`, `demo up/down/status` | 675, 676, 677, 679 (674 here) |
| Train | `train TASK` (tt_rsl_rl on the chips; free chips only, `--take-chips` to borrow and restore) | 680 |
| Integrate | `spec`, `check`, `bench` (one policy-server contract, no per-model code) | 681-684 |
| Simulate | `sim` (MuJoCo closed loop as a labelled smoke test; Isaac Sim over the env bridge) | 685 |
| Adapt | `dataset validate/convert` (LeRobot, ROS 2 bag), `finetune` (job shape; honest about backends) | 686 |
| Docs | guide, one walkthrough per command, demo walkthrough, contribution guide, README tables, blog draft | 687 |
| Publish | stack file replaces the scripts, README says reference app + licences, local tag (no transfer) | 706 |
| Dependency | co-host: done upstream except the org move of tt-cohost and publishing vision (Needs you) | 678 |

## Cards

| Card | Worktree / branch | Owns | Tickets |
|---|---|---|---|
| `core` | `~/tacit-wt/v3-core` / `v3/core` | CLI layout, `list`, `serve`, `status`, `stop`, `logs`, `demo`, stack files, `ui` verb, the command-job runner and `/api/robotics/{models,status,serve,stop,logs,demo}`, commands renderer, removal of `deploy/stack.sh`/`pull-models.sh`/hard-coded paths | 674 (repo side), 675, 676, 677, 679, 706 (code) |
| `policy` | `~/tacit-wt/v3-policy` / `v3/policy` | policy-server contract (doc, schema, recorded fixtures, CI check), our reference policy server on the contract, `spec`, `check`, `bench`, their API; real bundles on chip 3 | 681, 682, 683, 684 |
| `train` | `~/tacit-wt/v3-train` / `v3/train` | tt_rsl_rl tool install, chip holders and claims, `train` (+ `--take-chips`), `sim` (served-policy loop, checkpoint playback, Isaac bridge), their API; QuietBox 2 results | 680, 685 |
| `ui` | `~/tacit-wt/v3-ui` / `v3/ui` | web: the Robotics section (Models, a model's Spec/Check/Bench/Sim, Train, Datasets), the reference app grouped under it, mocks, browser tests, a11y, light/dark | UI of 675-686 |
| `cli` | `~/tt-cli-wt/robotics` / `jashan/tt-robotics` (tt-cli) | `tt robotics` forwarder (installs and runs tt-robotics), tool pin, README table, tests, `PR.md`, the team's local tt build | 675 (tt side) |
| `data` (staged) | `~/tacit-wt/v3-data` / `v3/data` | `dataset validate/convert`, `finetune` job shape and backends, their API | 686 |
| `qa` (staged) | `~/tacit-wt/v3-qa` / `v3/qa` | ACCEPTANCE.md on the real stack, human passes, ECC verification and browser-qa reports, regressions | all |
| `docs` (staged) | `~/tacit-wt/v3-docs` / `v3/docs` | user guide, walkthroughs, demo walkthrough, contribution guide, README tables, blog draft, the help/walkthrough agreement test, ticket notes | 687 |
| lead | `~/tacit` main | integration, contract, decisions, hardware schedule, STATUS, the last human pass before each merge | |

At most five workers run at once. `cli` is small and finishes first; then the lead enables `data`. `qa` starts
when the first slice of `core` is merged, `docs` when the command surface is stable (after the first slices of
`policy` and `train`).

## Order (top to bottom, the proposal's build order)

1. **Run** (core, with cli): layout, `list`, `serve`, `status`, `stop`, `logs`, then `demo` on one stack file,
   then `serve --stack`. ui builds the Models page against the contract mocks, then the real API.
2. **Integrate** (policy, in parallel): contract and recorded fixtures first (device-free), our reference server
   on the contract, `spec`, `check`, `bench`; on chip 3, stop the hung GR00T N1.7 and try N1.6, N1.5 and X-VLA
   for a real policy on this box.
3. **Train** (train, in parallel): tt_rsl_rl on the CPU backend first, then one chip, then chip claims and
   `--take-chips`; then `sim`.
4. **Adapt** (data), **acceptance** (qa) and **docs** (docs) as slots free up.
5. Finish: every ACCEPTANCE item passes or is explained, suites green, a local release tag, `STATUS.md` final,
   ticket notes in `tickets/` for the user to paste into Jira, Needs you.

## Hardware (four Blackhole chips, p300c, ids 0-3)

The user gave the team all four chips (DECISIONS 2). Owners are in `board.json` (`hardware`); only the owner serves
or stops on a chip; the lead grants and revokes. Start: chips 0-2 → `core` (the demo stack: vision, speech, llm),
chip 3 → `policy` (GR00T N1.7 is hung there since 01:49Z). `train` develops on the CPU backend and gets chip 3
from the lead when `policy` has its first hardware result, and a `--take-chips` window on chips 0-2 later. Stop
and start only through tt or tt-model, never `docker kill`/`rm -f`. At the end the demo stack is left running.

## Done means

1. Every item in `ACCEPTANCE.md` is PASS on this box, or NOT RUN with a reason that is not ours to fix (a push, a
   Hub upload, a GPU host, a framework that does not exist), and each PASS has evidence.
2. Each command was used once as a person would, in the terminal and in the browser, and the evidence says so.
3. `tt robotics --help` and every `tt robotics <verb> --help` match their walkthrough (a test checks it).
4. Every suite is green in both repositories, with the counts in `STATUS.md`.
5. The tt-cli branch is ready to push with `PR.md`; the Tacit work is on `main` with a local tag; nothing pushed.

## Needs the user (the team cannot do these)

- Push TT-Robotics `main` and the tag; push tt-cli `jashan/tt-robotics` and open its PR; close #140, #141, #149
  in its favour; merge #139.
- Move tt-cohost and this repository into the tenstorrent org (DEVSTACK-678, 706); publish the vision co-host package.
- Update the Jira tickets (drafts in `.orchestration/v3/tickets/`).
- Anything the team finds that needs Hyunggi Chang (GR00T on this box, the X-VLA bundle change).

## Watching, steering, stopping

- `tmux attach -t tt-robotics-v3`; `~/tacit/deploy/team/v3/board.sh`; `python3 ~/tacit/deploy/team/v3/peek.py <card> 20`.
- Talk to a card: `FROM=jashan ~/tacit/deploy/team/v3/msg.sh <card> "<message>"` (or `lead`).
- Pause: `touch ~/tacit/.orchestration/v3/STOP`; resume: delete it. State of the work: top of `~/tacit/STATUS.md`.
