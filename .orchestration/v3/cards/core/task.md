# Card: core — the Run stage (list, serve, status, stop, logs, demo) and the command layout

Tickets: DEVSTACK-675, 676, 677, 679; 674 (the repository side: stacks through `tt-model deploy`); 706 (code parts).
Worktree `~/tacit-wt/v3-core`, branch `v3/core`. Read first: `~/tacit/CLAUDE.md`, `.orchestration/v3/{PLAN,DECISIONS,
CONTRACT,ACCEPTANCE}.md`, the tickets' text in ACCEPTANCE (and Jira DEVSTACK-675..679 if you need the full text).

## Scope (the only places you change)

`backend/tt_robotics/cli/` (layout, `run.py`, `demo.py`, aliases in `_legacy.py`), `backend/tt_robotics/robotics/`
(`catalog.py`, `running.py`, `serving.py`, `stacks.py` — new), `backend/tt_robotics/{stack.py,board.py,recipes.py,
recipes/,commands.py,jobs.py,app.py}` (the parts these features need), `stacks/` (new), `deploy/` (remove
`stack.sh`, `pull-models.sh`, `stack.yaml`; fix hard-coded paths in what remains or remove what is dead),
`backend/tests/`, `tests/contract/`, `docs/LIFECYCLE.md`, `web/src/lib/mock/commands.ts` (only to keep the command
port equal to `commands.py`; tell `ui`). Ask the lead for anything else.

## What exists (from a map of the code, 2026-12-10)

- Typer CLI in `backend/tt_robotics/cli/__init__.py`; modules register with `register(app)`. Today's verbs: `serve`
  (the web app, foreground), `setup`, `recipes`, `status`, `up`, `down`, `open`, `vision build`, `run`, `skill …`,
  `audit`, `lesson`, `jobs`, `logs`, `cancel`, `task`, `dataset build|inspect`, `train`, `eval`, `export`, `deploy`,
  `sim serve|check`. Exit codes 0/1/2/7, JSON rules in `cli/common.py`.
- `up` (`backend/tt_robotics/stack.py:193`) calls the `tt-model` binary directly (`TT_ROBOTICS_TT_MODEL` or PATH; it
  must have the cohost kind, `cli/tt_model.py`), refuses held chips (`board.read`), builds vision if absent
  (`cli/vision.py`), serves groups in parallel with `tt-model serve … --detach`, waits, rolls back only what it
  served, starts the app (`python -m tt_robotics.cli serve`), records `run/state.json`. Hardware-verified in v2.
- Recipes: `backend/tt_robotics/recipes/default.toml` (groups, members, ports, status ports, optional GR00T).
- Status: `board.py` (`group_state`, `_probe_group`), `box.py` (`/api/box`), busy-vs-down in `models/base.py`
  (`health()`, `BUSY_GRACE_S` 120 s, `DOWN_FOR_S`). `status --json` shape in `docs/LIFECYCLE.md` and
  `tests/contract/status_*.json`.
- `commands.py` renders `tt tacit <verb> …` (old name) and `tt serve`/`tt model …`; `tests/contract/test_grammar.py`
  checks it against the CLI; `web/src/lib/mock/commands.ts` is its port.
- `deploy/stack.sh`, `deploy/pull-models.sh`, `deploy/stack.yaml` (v1) are still there; callers: `deploy/watchdog.py`,
  `deploy/systemd/tt-robotics-models.service`. Hard-coded `$HOME/tt-robotics` (does not exist here; the checkout is
  `~/tacit`) in `deploy/*`, `models/cohost-vision/build.sh`, `tests/e2e/*`, `scripts/e2e/*`, `backend/tools/*`,
  `showreel/*`; a literal `/home/jashan/tacit` in `showreel/lib/browser.mjs:14`, `showreel/render.mjs:19`.
- The live stack's record is `~/.tacit/run/state.json` (2.0.0b2 wrote it; `_legacy.py` reads the old home).
- tt-model deploy (tt-model-manager d121c50, tt's pin): `tt-model deploy up FILE [--print] [--keep-going]`,
  `deploy down FILE`, `deploy status FILE`; YAML `deployment:` + `instances: [{name, model, profile, chips, port,
  args}]`, unknown keys rejected (`src/tt_kernel/deploy.py`, `examples/deploy/` in `~/tt-model-manager` at d121c50).
  tt installs its pinned tt-model at `~/.local/share/tenstorrent/bin/tt-model`.

## Do, in this order (one slice per step: tests, human pass, evidence, review)

1. **Layout (v3 D3).** Panels Run/Train/Integrate/Simulate/Adapt, `demo` group with the reference app's verbs, hidden
   aliases for the old names (one stderr line, none with `--json`), the web-app server as `demo serve`, and `ui`
   (start the app if needed in the default home, print the URL). Commands renderer writes `tt robotics …` and
   `tt robotics demo …`; keep `test_grammar.py` and `commands.ts` equal. Empty `register` stubs are not needed for
   other cards' verbs: they add their own modules.
2. **`list` (675, v3 D5).** From `tt model list --json` (measure it: it took over 60 s here once; cache with a short
   TTL and say when the catalog is stale) filtered on `pipeline_tag: robotics`, plus perception models from the recipe
   (`role: perception`); columns name, role, hardware, cached, verified; `--json`, `--all`, `--cached` as on
   `tt model list`. If tt's JSON lacks `pipeline_tag`, tell the lead (the cli card adds the field).
   API `GET /api/robotics/models`.
3. **`serve MODEL` (676, v3 D6).** Exec `tt serve` with the same flags; confirmation for unverified comes from tt
   (check that it does; if it does not, ask before exec, `--yes` skips); next steps after ready. Test: same argv as
   `tt serve` for the same input (fake tt that records argv). API `POST /api/robotics/serve` as a command job
   (write the generic `jobs.run_command(argv, kind)`: subprocess, stderr → job log, stdout JSON → result, cancel →
   SIGTERM then SIGKILL).
4. **`status`, `stop`, `logs` (677, v3 D4).** `running()` from tt's `tt model ps --json` plus co-host members from each
   group's status port, busy-vs-down as `models/base.py` does, uptime, stack membership, the app. `stop NAME`
   → `tt model stop`; `logs NAME [-f]` → `tt model logs` (a job id still shows the job log). Co-host fixture with
   several published ports. API endpoints per CONTRACT 3.
5. **`demo` on one stack file (679, 706, v3 D7).** `stacks/reference.yaml` (deployment YAML) for the reference stack;
   `demo up/down/status` through tt-model deploy, keeping reuse, refusal of held chips, rollback of only what it
   started, optional GR00T, the app start, and `already running`. Output: reference app, not a product; HaMeR/MANO
   and VGGT non-commercial. Remove `deploy/stack.sh`, `pull-models.sh`, `stack.yaml` and fix or remove the
   hard-coded paths (keep what still has a caller working). `docs/LIFECYCLE.md` updated.
6. **`serve --stack`, `stop --stack` (674 here, 676.2, 677.3).** `stacks/gr00t-perception.yaml` (a policy plus
   perception, no language model hard-coded, comments show how to add one). Exit 0 only when every endpoint answers;
   a failed instance rolls back with one failure card naming it; `--keep-going`.

## Hardware

You own chips 0, 1, 2 (the demo stack: vision, speech, gpt-oss; the app on :8710 is 2.0.0b2 from tt). Chip 3 belongs
to `policy`; ask the lead for a window when a step needs it (676.1, 677.1 with a policy). Stop and start only through
tt or tt-model. Cold `demo up` takes minutes per group: plan your hardware passes, and leave the demo stack up when
you are not testing `down`. Tests never touch the real stack (scratch homes, fakes).

## Merge gate (per slice)

`backend/tests` and `tests/contract` green with the worktree's interpreter; the ACCEPTANCE rows of the slice PASS
with evidence in `.orchestration/v3/evidence/core/`; the human pass (`<ticket>-human.md`: fresh `bash -l`, the
documented commands, real output, each DoD point checked, `date -u` times); an ECC `verification-loop` report at the
end of the evidence file (Build/Types/Lint/Tests/Security/Diff + Target acceptance on this box). CONTRACT sections 1-4
updated to what you built. Then set State: review and message the lead.

## Rules

Commits: small, imperative subject, a body that says why, no AI attribution, never push. Only the files the change
needs. `source ~/tacit/.orchestration/v3/env.sh` in every shell. Read `inbox.md` between steps; keep `status.md`
true (State, what works, next, blockers).
