# Status: cli
State: running
Updated: 2026-11-30T17:15:40+00:00

## Works
- Phase A tt-model (tt-model-manager 4986b0f) installed isolated: `~/.local/share/tacit-v2/tt-model-4986b0f/bin/tt-model`; cohost launcher resolves. `~/tacit/.tools/ttm` -> its venv (gitignored). `env.sh` verified (no change needed).
- Branch C `jashan/cohost-bundles` (`~/tt-cli-wt/cohost-bundles`, from origin/main e67cf29):
  - 8be50bd serve: accept a local package's tt_kernel_manifest.json path (tt serve / model stop / model logs).
  - e628665 serve, ps: judge cohost and non-OpenAI bundles by their own readiness (new `backends/serving/readiness.py`; watched serve + `tt model ps`).
  - `uv run pytest`: 2046 passed, 11 skipped, 2 failed. The 2 also fail on untouched main (they hard-code cwd=/tmp; `/tmp/.env` here belongs to another user). Environmental.
- `tt` from branch C (8be50bd) installed in `~/.local/share/tacit-v2/bin` (nothing in ~/.local/bin).
- Pulls through `tt model pull --bundle`: 7 bundles OK in 12 min, ~77 GB (evidence/cli/pulls/summary.tsv). 204 GB free.
- Served through tt, detached and pinned, 17:15Z: speech chip 1 :21010-21013, llm chip 2 :21020 (p150), gr00t chip 3 :21030. Waiting for ready (evidence/cli/serve/ready.tsv).

## Decisions
- Vision members pinned to the revisions build.sh pins (2026-10-05, namespace/name@sha through `tt model pull`), not Hub head. Why: head RF-DETR (b0fc345d7433) imports `orjson`, which the VGGT base venv lacks, so the cohost image fails its own import check (evidence/cli/vision-build.log, first attempt). Pinned revisions reproduce the v1 image exactly. All four heads are still on tt-metal 8b98410e73, but their venvs diverged.

## Next
- Re-pull pinned vision members + build (running), serve vision on chip 0 through tt by manifest path, health checks, bringup.md, chips -> lead, message lead and cards.
- Then PR C: catalog engine cohost, serve_details for local manifest + cohost members, cohost progress phases from the captured speech boot log, --device warning names --device-id.

## Blockers

## For the lead
- `tacit vision build` (app card) must pin member image revisions (`changh95/<member>@<sha>`), not pull head: head RF-DETR no longer fits the VGGT base (missing orjson). Revisions: vggt 5904b641, hamer 843986ed, gaze-lle d833eaf3, rf-detr 4d1ac7a8.

## Needs the user
