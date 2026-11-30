# Handoff: ui, slice 2 (qa fixes, checklist 6 data layer, checklist 7 Box)

Branch `v2/ui` at **932e174** in `~/tacit-wt/v2-ui`, main (e6be22a) merged in at a3fc42c with no
conflicts; main has no `web/` changes since, so `git merge --no-ff v2/ui` is clean. Web only.
Slice 1 (checklist 1-5) is on main already (2698528).

## What is in it

| Commit | What |
|---|---|
| 9edad04 | qa review of 513764d: (2) at 390px the title keeps its room (box menu dot only below 640px, count kept in its accessible name; theme switcher moves into the drawer); (4) About uses Vesper `Code`, no mid-flag wrap; (7) mock `/api/health` is the v2 shape. (3) "see-through light drawer" was a capture 60ms into Vesper's 0.2s fade; settled it is opaque over a 0.6 scrim; the drawer test checks that. (1) was 91bf66f. |
| f3d2838 | Data layer for CONTRACT 2/3: `JobV2`, typed `JobEvent`, `PipelineStep`, robot v2 types; `lib/api/v2.ts`; `lib/jobs.ts` (`useJobs`, `usePipeline`, `useSkillPipeline`, `useJobFeed` = whole log by line number + socket events keyed on `"type"` + polling fallback, `useCommandPreview` for `POST /api/pipeline/preview`, `useRunStep`, `useCancelJob`). Mock: one v2 job engine (snapshot, log and socket events all computed from elapsed time); processing replays the real captured job_7e097eae (34 lines) at 1/8 time; robot v2 routes with Wilson intervals and seeded history; pipeline + preview routes; a TACIT_FAULT-like switch; cancel via `cancelling`. The v1 `useJob` ignores typed events, so old pages keep working on v2 sockets. |
| 4572311 | Box rebuilt on Vesper (brief 9): cards and device cards (state glyph, members with p50, TEMP/POWER/VOLTAGE/AICLK), models table, setup + serve steps from `/api/pipeline` as step panels. `PipelineStepPanel` binds any backend step to the panel (backend preview of edited params per DECISIONS 25, `applyFlags` removed; Run with params; the job's stages/progress/log/failure card). FailureCard uses action kinds. |
| 930419d | Optional groups (DECISIONS 22): booting GR00T = "booting (optional)", amber 8/9 in the header with the reason in its accessible name, info note on Box, amber sidebar dot; red only for a required group down or blocked. Preview `unrendered` named under the edited command. |
| 932e174 | Checked against the app on the real stack (my scratch backend on :18713, models read-only): board names `p300c #1/#2` (cards group by them; badge P300C×2), optional absent = Off (neutral), booting required group wording, no empty live log for a job-less step. Log viewer: no snap-back when a line lands between a scroll and its event. |

## Decisions (mine)

- **Box shows commands, not serve/stop buttons.** The contract has no serve or stop endpoints, and
  each chip belongs to whoever started it (board.json). Box shows each group's exact `tt serve`, and
  copies `tt model logs … --follow` and `tt model stop …` from the menus.
- **Board state comes from the serve steps.** `/api/box` has no board state; the header, footer,
  sidebar and Box combine it with `/api/pipeline`'s serve steps (`state`, `optional`).
- **One mock job engine** for v1 and v2 kinds, deterministic from elapsed time; mock switches
  `tacit.mock.fault` (kinds), `tacit.mock.gr00t` (booting|down), `tacit.mock.down` (a group). None
  of it is in the real build (checked: 0 `tacit.mock` strings in dist).

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui/web
npm run typecheck && npm run lint && npm test && npm run build    # vitest 35/35
grep -l 'mockFetch\|tacit.mock\|page-primitives' dist/assets/*.js | wc -l   # 0
npx playwright test --project=smoke                               # 47 (incl. axe on gallery and Box, light+dark)
```

At 932e174: typecheck, lint, build green; vitest 35/35; mock Playwright 66/66 (47 smoke + 19
screenshots), log `evidence/ui/slice2/e2e.txt`; screenshots of every route light/dark in
`evidence/ui/slice2/*.png`; real-stack Box light/dark and the API it read in
`evidence/ui/slice2/real/` (Speech was booting then came up; GR00T absent, optional).

## For qa

Box test ids changed: `chip-map`, `chip-{id}`, `chip-panel-{id}` are gone; now `board`, `card-{i}`,
`device-{id}` (with `data-state`), `models-table`, `model-{name}`, `serve-steps`, `box-alert`
(required group down), `box-optional`, `box-booting`, `box-recheck`. `flows.spec.ts` F7 uses the old
ones.

## Next

Skills (checklist 8), Skill → Pipeline (9) on `PipelineStepPanel` with the robot results, New skill,
Runs (10, with qa's 5 and 6), the cut (13), accessibility pass (14).
