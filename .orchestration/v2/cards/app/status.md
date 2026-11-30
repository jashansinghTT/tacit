# Status: app
State: running
Updated: 2026-11-30T19:21:01+00:00

## Works
- Merged into main: slices 1-7, tacit run (37c3ff6). Release v2.0.0b1 = bde41724264e4cb08714a13b7c14a7419c35d730.
- **Ready to merge: v2/app at 9cec6e7** (11 commits on 37c3ff6): deploy --port (DECISIONS 28); qa's fixes (evidence
  cites the job log line, traceback to a side file, multi-line log text split, tacit logs on stdout, ONNX+MCAP in the
  robot extra); backend reads URLs/chips/ports from the active recipe; stage and step chip labels from the recipe;
  README/OVERVIEW quick start; API.md CONTRACT 4 section. See handoff.md.
- **Ready if DECISIONS 27 passes: v2/app-layout27 at 593434d** (one commit on v2/app: GR00T chip 0, vision chip 3,
  regenerated contract files). After it merges: release again.
- Tests: backend 174, contract 46, sim 118 + 4 skipped.

## Next
- On request: apply the layout, re-release. Then slice 8 on the real box when a window is granted, or qa's Done-3
  writer quality findings if the lead assigns them.

## Blockers
None.

## For the lead
- Merge v2/app first, then v2/app-layout27 if the placement test passes (it only changes the recipe, contract files
  and overview: the backend follows the recipe since 4865ba1/fc3cb3e).
- qa's Done-3 content findings are not done; I can take them.

## Needs the user
- Pushing the v2.0.0b1 tag (later, when the release is final).
