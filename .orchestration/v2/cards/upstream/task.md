# Card `upstream`: move Tacit and tt-cli to tt-model `main` (cohost via tt-cohost)

Owner: `tacit-v2-upstream`. Started 2026-12-01 by the planning session at the user's request ("do these things",
the "Needs you" list in `STATUS.md`). Read `research/ttcli.md` sections 1.6, D5-D7 and section 6 ("Upstream,
in order") first, then `evidence/cli/bringup.md`, `evidence/app/vision-build.md`, DECISIONS 3, 15, 31, 42.

## Where things stand

- Published: Tacit `v2.0.0b1` = `7b40637` (github.com/jashansinghTT/tacit, tag pushed). tt-cli PRs open:
  #137 installer-test fix, #138 install lock, #139 cohost bundles (C, `jashan/cohost-bundles`, to `main`),
  #140 `tt tacit` (A, `jashan/tacit-command`, to `beta/1.3`), #141 `tt launch tacit` (B, `jashan/launch-tacit`,
  draft on #129). Test-only branch `jashan/tacit-integration` merges all of them. Worktrees: `~/tt-cli-wt/`.
- tt-model-manager #214 is merged: `main` d121c50 has the cohost kind, run by the tt-cohost package
  (github.com/jashansinghTT/tt-cohost; its runtime import is tt-cohost PR #1, the user's own, still open).
- Everything Tacit runs today uses the OLD in-tree runtime (`python -m tt_kernel.cohost.launch`, tt-model
  4986b0f): the published speech bundle `jashansinghTT/cohost-speech-blackhole` (r3) and Tacit's local vision
  build (`tacit vision build`, `models/cohost-vision/`). tt-model `main` launches `python -m tt_cohost.launch`,
  which those images do not contain.

## Goal, in order (each step verified before the next; record every result in `evidence/upstream/`)

1. **tt-cohost.** If tt-cohost PR #1 is green and mergeable, merge it (the user's own repo) so cohost images pin a
   commit on its `main`; otherwise pin its head sha and say why.
2. **Speech r4.** Rebuild `jashansinghTT/cohost-speech-blackhole` with tt-model `main` (`runtime.base_image` +
   `runtime.tt_cohost` at the tt-cohost sha), so its image runs `tt_cohost.launch` and its `.repo` label is right.
   Validate on chip 1 with tt-model `main` (stop r3 through tt first): every member ready, a real request to
   Whisper and S2 Pro. Then publish it as a new revision of that repo (r3 stays in its history).
3. **Vision on the new runtime.** Port `tacit vision build` and `models/cohost-vision/` to tt-model `main`'s
   package flow (base image + tt-cohost + the member code trees), keep it a LOCAL build (do NOT publish: MANO's
   licence forbids redistributing its model files). Validate on chip 0. Branch `v2/upstream` in a Tacit worktree,
   tests green, merge to `main` (you are the integrator for this card), cut and push release `v2.0.0b2` (built UI
   inside, as `scripts/` and `evidence/app/release.md` describe) and push `main`.
4. **tt-cli pins.** On `jashan/cohost-bundles` (#139): pin tt-model to tt-model-manager `main` (d121c50 or
   newer). On `jashan/tacit-command` (#140) and `jashan/launch-tacit` (#141): pin Tacit to `v2.0.0b2`. Run each
   branch's suite (`-k "not refreshes_a_stale_cache_once"`, never that test on this box), push the new commits
   (fast-forward only, never force), re-merge them into `jashan/tacit-integration` and push it. Update each PR's
   "How to test" (drop the 4986b0f tt-model step) through `gh api -X PATCH repos/tenstorrent/tt-cli/pulls/N
   -F body=@file` (`gh pr edit` fails on this repo), and Tacit's `docs/TESTING.md` step B2.
5. **Hardware check** with the integration `tt` and no tt-model override: cold `tt launch tacit` (all groups on
   the new runtime), re-run says already running, `tt model ps` healthy, a skill ingested, `tt launch stop tacit`.

## Rules for this card

- Allowed pushes and uploads, only after the step's tests pass: fast-forward pushes to the five PR branches and
  `jashan/tacit-integration` on tenstorrent/tt-cli; Tacit `main` and new release tags on jashansinghTT/tacit;
  the speech bundle's new revision on Hugging Face; merging tt-cohost PR #1. Nothing else (no new PRs, no
  publishing the vision bundle, no Slack).
- No AI attribution in commits, tags or PR text (Tacit's CLAUDE.md, tt-cli's `.claude/skills/feature-branch-pr`).
- You own chips 0-3 (`board.json`). Stop models only through tt or tt-model; never `docker kill`/`rm -f`. The QA
  app on :18714 and the planning session's preview on :8790 use the running models; they may go down, that is fine.
- Keep `df -h /` above 60 GB; remove only images this card built or pulled.
- GR00T stays optional and is not this card's problem (DECISIONS 31).
- If a step cannot be done (a missing permission, a failing upstream), write why under "Needs the user", skip what
  depends on it, and do the rest.

## Gate

Steps 1-5 done (or each skip explained), every suite green, `STATUS.md` "Needs you" updated, handoff written.

When the gate is met: write `handoff.md`, set State: done, and recreate `.orchestration/v2/DONE` (the v2.0.0b1
marker was moved to `DONE-2.0.0b1` so the supervisor could run this card).
