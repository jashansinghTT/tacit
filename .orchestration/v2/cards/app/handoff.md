# Handoff: app, slice 3 (tt contract) with the vision build, release.sh and CLI output

Branch `v2/app` at `b0e07c4`, 6 commits on main `19b042b` (slices 1, 2 and TACIT_FAULT are already merged):

```
b0e07c4 Add tacit recipes, status, up and down for the tt contract
8e30f5f Wrap the text inside failure cards
0dd143a Call the setup step done only with the models and the samples
37480f2 Add deploy/release.sh for local release commits with the built UI
db1e1b2 Add tacit vision build from pinned member images
fd9a46a Add tt-style terminal output and tt-model resolution for the CLI
```

## What it gives
- **tacit recipes --json / status --json / up / down** (CONTRACT 5, ttcli.md D9/D10): backend/tacit/board.py
  (group states ready/booting/absent/blocked from docker + the models' health and co-host status; a group is
  ours by container name on its chips, not manifest path or repo label), backend/tacit/stack.py (recipe and
  status JSON, state.json provenance, up with refusal/reuse/parallel serve/wait/rollback of only what this run
  served, the app started detached on 8710 or the next free port, down that stops only what up started and
  checks the pid and home before signalling), backend/tacit/cli/stack.py (the verbs).
- **Contract files for tt-cli**: tests/contract/recipes.json, status_up.json, status_down.json, written by
  tests/contract/test_fixtures.py with installed-style paths (home /home/user/.tacit). The cli card copies them.
- **tacit vision build** with the pinned members (your item 3), **deploy/release.sh** (item 4), tt-style CLI
  output (cli/ui.py) and tt-model resolution (cli/tt_model.py).
- Your two notes: the setup step is done only with the models and the required samples (else it says what is
  missing, "N of M sample videos (k optional skipped)"); the vision group served from ~/tacit/build is
  recognised by container name from any TACIT_HOME, reported as reused (`not started by tacit` in status,
  `left running` in down) and never rebuilt.
- docs/API.md v2 gains "The tt contract" section.

## Gate evidence
- `.venv/bin/python -m pytest tests/contract -q` → **30 passed** (board states incl. foreign holder, same bundle
  on the wrong chip, foreign port, partial co-host, speech's wrong repo label, no docker; up: free board in
  parallel with exact argv, already running, reuse by name, booting waited for, blocked refusal, rollback of
  only what this run served, failed serve that left a container, ready groups kept, port next/pinned; down:
  stops only what up started, --keep-models, never kills a non-Tacit pid or another home's app, idempotent,
  --json keeps stdout clean; the three fixtures; every CONTRACT 4 name exists or is listed as not yet).
- `.venv/bin/python -m pytest backend/tests -q` → **105 passed**; `cd sim && ../.venv/bin/python -m pytest tests -q`
  → **37 passed, 2 skipped**.
- Real box, reuse only (DECISIONS 20): evidence/app/slice3-up-down.md. status matches reality (8/9, gr00t
  booting, all "not started by tacit"); `up` with the default recipe reuses all four, GR00T never readies, so it
  fails without stopping anything and without starting the app; `up --recipe <default minus gr00t>` reuses three
  groups and starts the app (1.0 s), a second up says "already running", `down` stops only the app, a second
  down says "Nothing to stop"; the same four containers ran before and after.
- Vision build on the box: evidence/app/vision-build.md. Release: evidence/app/release.md.

## After merging
- Re-run `deploy/release.sh --force` so the v2.0.0b1 release commit contains `tacit up`/`down`, and give the cli
  card the new sha.
- Run the contract tests on main with `.venv/bin/python -m pytest tests/contract` (root pyproject testpaths).

## Open points (next slice unless you decide otherwise)
- With GR00T stuck booting, `tacit up` on the default recipe cannot succeed on this box (it waits `--wait`, 30 min
  by default, then fails). **Proposal:** a recipe group may be `optional = true` (GR00T: only the GR00T baseline
  needs it); up then waits for it but starts the app anyway and status shows it booting. Needs a CONTRACT 5 /
  tt-cli decision ("already running" and "ready" would ignore optional groups), so I did not do it.
- /api/pipeline serve steps still judge by health alone (gr00t shows idle, not booting); switching them to the
  board (cached) is next.
- The backend still reads model ports from deploy/stack.yaml or built-in defaults (equal to the default recipe);
  a recipe with other ports would need the backend to read the active recipe (run/state.json → recipe_path).
