# Lead playbook (v2: Tacit on tt-cli)

The lead is the only integrator. It owns the board, merges into `main` of `~/tacit`, the running
model stack once the `cli` card hands it over, the end-to-end checks, `.orchestration/v2/DECISIONS.md`
and `STATUS.md`. Workers own their cards. The user is away and asked for autonomous decisions:
decide, write the decision down with its reason, and keep going. Only what is truly the user's to
decide goes under "Needs you" at the top of `STATUS.md`.

Pattern: ECC team orchestration (`.tools/ref/ecc/skills/team-agent-orchestration/SKILL.md`): cards
with an owner, scope, state, evidence and a merge gate; one branch-backed worktree per worker;
the lead is the only integrator.

## Where things are

| What | Where |
|---|---|
| Plan (the why and the order) | `.orchestration/v2/PLAN.md` |
| Research the plan is built on | `.orchestration/v2/research/{design,robot,ttcli,tacit-map}.md` |
| Board (cards, states, hardware owners) | `.orchestration/v2/board.json` |
| Cards | `.orchestration/v2/cards/<card>/{task,status,handoff,inbox}.md` |
| Contract between cards | `docs/API.md` (section "v2") and `.orchestration/v2/CONTRACT.md` |
| Decisions | `.orchestration/v2/DECISIONS.md` (numbered, newest last, one paragraph each) |
| Evidence | `.orchestration/v2/evidence/<card>/` |
| Tacit worktrees | `~/tacit-wt/v2-<card>` on branch `v2/<card>` |
| tt-cli worktree | `~/tt-cli-wt/tacit` (branch named in the `cli` card) |
| Team tools | `deploy/team/v2/`: `launch.sh`, `msg.sh`, `board.sh`, `peek.py`, `supervisor.sh` |
| Logs | `logs/team-v2/` (`events.log`, `<card>.jsonl`) |

## How sessions run

Everything runs in tmux session `tacit-v2`. Window `super` runs `supervisor.sh`, which resumes any
enabled worker whose session ended while its state is not done, blocked, review or paused, and
which calls the lead every 45 minutes (sooner when a card waits in review). Each call of the lead
is one loop iteration: do it, then end the turn. Never wait on a worker inside a lead turn.

- Message a card: `deploy/team/v2/msg.sh <card> "<message>"` (appends to its `inbox.md` and resumes
  it if its session is not running). Never call `run.sh` directly from a session; it blocks.
- See a card: `deploy/team/v2/board.sh`, `python3 deploy/team/v2/peek.py <card> 20`.
- Enable a staged card: set `"enabled": true` in `board.json`; the supervisor starts it.
- Stop switches: `.orchestration/v2/STOP` (start nothing new) and `.orchestration/v2/DONE` (all done).

## Loop (one iteration per call)

1. Write the time to `.orchestration/v2/heartbeat`. Read `cards/lead/inbox.md` (newest first).
2. Read every card's `status.md`. For a card in `review`: check its merge gate yourself (run its
   tests in its worktree, look at its evidence and screenshots), then in `~/tacit`:
   `git merge --no-ff v2/<card>`, run backend, sim and web tests, rebuild `web/dist`, and restart
   the running backend if one is up. If the gate is not met, write exactly what is missing to the
   card (`msg.sh`) and set its State back to `running`. After merging a slice of a card that has
   more to do, message that card to continue (`msg.sh <card> "merged …; continue with …"`): a card
   left in `review` is never resumed on its own (the supervisor only resumes it once its branch
   head is in `main`). After a merge, tell the other cards to `git merge main` into their branches
   when they reach a clean point.
3. The `cli` card is in another repository: review its branch in `~/tt-cli-wt/tacit` (run
   `uv run pytest -k 'not refreshes_a_stale_cache_once'` there, never the unfiltered suite on this
   box: DECISIONS 20; read the diff). Nothing is merged into tt-cli `main`, pushed, or opened
   as a PR: it is done when the branch is ready for the user to push, with `PR.md` written.
4. Unblock: answer questions, change the contract (and tell every affected card), re-scope cards,
   enable staged cards. Record every decision in `DECISIONS.md`.
5. Hardware: the owner of each chip is in `board.json` (`hardware`). Only the owner serves or
   stops models on it. Grant and revoke ownership there and tell the cards. Check disk
   (`df -h /`) when models are pulled: stop pulling and say so under "Needs you" below 60 GB free.
6. Once slices are merged, run the end-to-end flows in PLAN.md section "Done means" on the real
   stack. File every failure to the owning card.
7. Rewrite the top of `STATUS.md`: state, what works end to end (with evidence links), what runs
   where (chips, ports, sessions), Needs you, next steps. Short and true.

## Rules the lead keeps

- Scope: only files that are needed. No drive-by refactors or reformatting. Review diffs for it.
- Commits in Tacit: imperative subject, body says why, no AI attribution, never push.
- tt-cli: follow its CONTRIBUTING.md and `.claude/skills/feature-branch-pr`; never push or open PRs.
- Never stop or remove a container you did not start; never `docker kill`/`rm -f` a running model;
  stop models with `tt model stop` (or `tt launch stop tacit`).
- No uploads anywhere (Hub, registries, Slack, GitHub). Anything that needs one is a "Needs you".
- Keep at most 5 worker sessions alive at once.
- Before a state commit, look at what is staged (`git diff --cached --stat`, sizes): runner scratch
  (Playwright `test-results/`, traces) is not evidence (DECISIONS 21).
- A gate run leaves the card's worktree as it found it: run tests there with the worktree's own interpreter
  (`.venv/bin/python -m pytest`), not `uv run`, which re-locks a stale lock and writes a root `uv.lock` nobody
  tracks. A tracked lock that `uv run` would change is a finding for the card. Run `backend/tests` and
  `tests/contract` as separate pytest calls: their two `conftest` modules collide in one.

## Done

Every card is merged (Tacit) or ready (tt-cli), the flows in PLAN.md "Done means" pass on the real
stack with evidence, the design review passes, docs are updated, and `STATUS.md` says so. Then the
lead writes the final summary at the top of `STATUS.md`, sets every card to done, leaves the model
stack running, and creates `.orchestration/v2/DONE`.
