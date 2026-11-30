# Handoff: app, optional groups (DECISIONS 22), serve steps from the board, pipeline preview (DECISIONS 25)

Branch `v2/app` at `4e4cea6`, 3 commits on main `84b80f7` (slices 4-5 are merged):

```
4e4cea6 Report a booting optional group once in tacit up
d6eec80 Show serve steps from the board and preview edited step commands
c94cd6b Let tacit up start the app without waiting for optional groups
```

## What it gives (your 17:57 items 2 and 4, and 18:12)
- **Optional groups** (DECISIONS 22, CONTRACT 5): `optional = true` on gr00t in the default recipe. `tacit up`
  serves or reuses an optional group but never waits for it; a blocked chip or failed serve there is a note,
  not a refusal. `status --json`: `ready` from the required groups + app, `degraded` when an optional group is
  not ready, `optional` per group; `recipes --json` lists `optional` per group. Contract files regenerated, plus
  a new **tests/contract/status_degraded.json** (required ready, app up, gr00t booting) for tt-cli's fakes.
  Note: `status_down.json` has `degraded: true` (gr00t absent), per the contract's literal rule; tt checks `ready` first.
- **Serve steps from the board** (cached 4 s): ready → done, booting → running ("Booting · k of n answering"),
  blocked → failed (names the holder), absent → idle; steps carry `state` and `optional`.
- **POST /api/pipeline/preview** {skill_id|null, key, params} → {command, argv, unrendered, missing}, rendered by
  tacit.commands through `commands.GRAMMAR` (the CONTRACT 4 grammar as data: API param → positional or flag).
  Unedited params give the step's own command (tested over every runnable step); edited params with no flag
  are listed as `unrendered`; an unknown positional gives `missing` and a null command.
- docs/API.md updated for all three.

## Gate evidence
- backend **125 passed**, tests/contract **37 passed**, sim **37 passed, 2 skipped** (worktree, .venv).
- Real box on :18711 (your port note), reuse only: evidence/app/optional-groups.md. `tacit up` on the
  **default** recipe now finishes with GR00T booting (reused, "the app does not wait for it"), status ready +
  degraded, /api/pipeline shows gr00t "running · Booting · 0 of 1 answering · optional", a preview call renders
  `tt tacit dataset build <skill> --preset quick --episodes 200`, down stops only the app; same containers
  before and after.

## After merging
- I re-run `deploy/release.sh --force` and send you the sha (I held it back so the release carries optional
  GR00T, which `tt launch tacit` on this box needs while GR00T hangs). Or run it yourself.
- ui: call the preview endpoint instead of applyFlags; show `unrendered` params as "UI only" if any.
- cli: copy tests/contract/*.json again (status_degraded.json is new; groups carry `optional`).
