# Card `cli`: Tacit in tt-cli, and the first bring-up through tt

Owner: `tacit-v2-cli`. Repository: tt-cli (`~/tt-cli`, origin `tenstorrent/tt-cli`). You work in
worktrees under `~/tt-cli-wt/` and never push. Lead: see `~/tacit/.orchestration/v2/LEAD.md`.

## Read first

- `~/tacit/.orchestration/v2/{PLAN,DECISIONS,CONTRACT}.md`
- `~/tacit/.orchestration/v2/research/ttcli.md`: **your design, all of it** (decisions D1-D10, UX in
  section 3, the contract in section 4, file lists in sections 5-6, tests and hardware plan in 7).
- `research/tacit-map.md` sections 7-9 (Tacit's deploy scripts and this box).
- In tt-cli: `CONTRIBUTING.md`, `docs/cli-output.md`, `docs/serve-progress-contract.md`,
  `.claude/skills/feature-branch-pr/`, and PRs #121 (`tt bio`), #129 (`tt launch deep-research`),
  #128 (beta process) with `gh pr view/diff -R tenstorrent/tt-cli`.
- ECC reference skills (`~/tacit/.tools/ref/ecc/skills/`): `python-testing`, `tdd-workflow`,
  `verification-loop`.

## Goal

`tt launch tacit`, `tt launch stop tacit` and `tt tacit …` working end to end on this box, plus
cohost-aware `tt serve` / `tt model ps` / manifest paths, as three reviewable branches, each with a
`PR.md` (title and body ready for the user to open). Nothing is pushed or opened.

## Order of work

**Step 1, first because everyone waits on it: bring the stack up through tt.**
1. Phase A tt-model (DECISIONS 3), isolated:
   `UV_TOOL_DIR=$HOME/.local/share/tacit-v2/uv-tools UV_TOOL_BIN_DIR=$HOME/.local/share/tacit-v2/tt-model-4986b0f/bin uv tool install --python 3.10 --force "tt-model @ git+https://github.com/tenstorrent/tt-model-manager@4986b0f"`.
   Check `tt-model --version` and that it loads a cohost manifest. Make Tacit's existing scripts find
   it: `ln -sfn $HOME/.local/share/tacit-v2/uv-tools/tt-model ~/tacit/.tools/ttm` (gitignored).
2. Write `~/tacit/.orchestration/v2/env.sh` (sourced by every session): `TT_TOOL_BIN_TT_MODEL` and
   `TACIT_TT_MODEL` pointing at that binary; PATH with `~/.local/share/tacit-v2/bin` (where your
   local `tt` builds go) and Node 24 (`~/.local/opt/node-v24.22.3-linux-x64/bin`); `npm_config_cache`.
3. Branch C (`jashan/cohost-bundles` from `origin/main`, worktree `~/tt-cli-wt/cohost-bundles`): first
   commit only the small change that routes an existing `…/tt_kernel_manifest.json` path through
   `tt serve` / `tt model stop` / `tt model logs` (with tests). Install that branch as `tt` into
   `~/.local/share/tacit-v2/bin` (`UV_TOOL_BIN_DIR=… UV_TOOL_DIR=~/.local/share/tacit-v2/uv-tools uv tool install --force <worktree>`), never into `~/.local/bin`.
4. Pull what the recipe needs (`tt model pull <bundle>`; check `df -h /` first and stay above the
   60 GB floor). Build the vision group with `~/tacit/models/cohost-vision/build.sh` (no code change;
   it uses `.tools/ttm`).
5. Serve the four groups through tt, each pinned, detached (CONTRACT section 6):
   `tt serve <bundle or manifest path> --device-id N --port P --profile p150 --detach -y` (GR00T:
   its `default` profile). Check every member's health and both status ports. Never stop a container
   you did not start.
6. Record times and sizes in `~/tacit/.orchestration/v2/evidence/cli/bringup.md`. Set the chips'
   owner to `lead` in `board.json`, and message the lead and every card that the real stack is up.

**Step 2: finish PR C** (ttcli.md section 5, PR C): kind-aware readiness (cohost status port; `/health`
for non-OpenAI bundles), cohost progress phases from a captured boot log, `tt model ps` health for
cohost and non-OpenAI rows, catalog engine `cohost`, tests. Hardware check H0 in a window the lead
grants (it restarts the speech group).

**Step 3: PR A** (`jashan/tacit-command` from `origin/beta/1.3`, worktree `~/tt-cli-wt/tacit-command`):
`tt tacit` forwarding as in ttcli.md 3.4 and 5, with the verb list from CONTRACT section 4 (no
`exchange`). Fakes read Tacit's contract files (`~/tacit/tests/contract/*.json` once the `app` card
writes them; until then, write fixtures from CONTRACT section 5 and replace them later).

**Step 4: PR B** (`jashan/launch-tacit` stacked on `origin/raahem/launch-deep-research`, worktree
`~/tt-cli-wt/launch-tacit`): `RecipeApp` lifted in its first commit with no behaviour change, then
`tt launch tacit` / `stop` as ttcli.md 3.1-3.3 and D9.

**Step 5: integration and hardware.** A local branch `jashan/tacit-integration` (worktree
`~/tt-cli-wt/integration`) merging B (which contains #129), A and C. Install it as the `tt` in
`~/.local/share/tacit-v2/bin`. Install Tacit through tt from the local repo (ttcli.md 7.4: a copy of
`supplement.toml` with `repo = "file:///home/jashan/tacit"` and `TT_MANIFEST_PATH`, or
`TT_TOOL_BIN_TACIT`). Run H1-H19 in a hardware window the lead grants; record every result in
`evidence/cli/hardware.md`.

## Scope

tt-cli worktrees only, plus Tacit's gitignored `.tools/ttm` symlink, `env.sh`, and your evidence and
status files. Tacit code belongs to the `app` card: ask for what you need through the lead.

## Merge gate

- `uv run pytest` green on each of the three branches (counts in `handoff.md`).
- Step 1 done and the stack handed over; H0-H19 recorded with results.
- `PR.md` in each worktree root (not committed): title, body in the repo's PR style (see
  `.claude/skills/feature-branch-pr`), testing table, base branch, "depends on".

## Notes

- Commits: follow tt-cli's conventions; no AI attribution (the repo's skill says so).
- Every `tt` or `tt-model` command you run uses `env.sh`. Never `docker kill`/`rm -f` a model.
- If a step needs the user (push, publish, upstream review), write it in `status.md` under
  "Needs the user" and continue with what you can do.
