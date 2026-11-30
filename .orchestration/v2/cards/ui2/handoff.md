# Handoff: ui2, slice 2 (Skill → Lesson, Skill → Audit, Settings)

Merge **412c874** on branch `v2/ui2` (`~/tacit-wt/v2-ui2`; the worktree is clean and equals that commit).
main 7d3cb14 (ui's slice 4) is merged in at 412c874: the one conflict, `web/src/components/skill/TwinTab.tsx`
(modified on main, deleted here), is resolved by keeping the deletion, as you asked; nothing imports it, and the
Lesson tab loads TwinViewer lazily without the layer toggles. `git merge --no-ff v2/ui2` on main is clean. Web only.
Slice 1 (Lessons, the player) is on main as c27a157. With this slice the card's checklist steps 11 and 12 are
built; what is left is the persona/exchange removal, which waits for ui's cut to reach main (below).

## What is in it

| Commit | What |
|---|---|
| 6c22111 | Settings: General (theme, lesson language remembered and shared with the player), Box (backend URL, home, version, recipe, host, each group's chip/ports/state, the backend's `tt model ps` from `/api/box` `ps_command`), Data (`/api/health` `data`, where exports go, the consent text as one constant New skill also uses), About. Falls back to text without the new fields. |
| 5fa6c76 | The Vesper sample-footage credit as `components/media/FootageLine.tsx`, used by the player, Skill → Lesson and the Audit expert video. |
| 996c1a7 | Skill → Lesson (video with overlay chips and lazy 3D, steps with their whys and an inline Answer by voice or typing for drafted whys and open coach questions, safety, the work instruction in Vesper type with a download, quiz preview, "Open as a trainee"; the tab count is the steps that wait for the expert; `?tab=sop|answer|twin` land on those parts). Skill → Audit (StepPanel with the video upload and worker name, the backend's preview command, then the job's own; stages, log, failure card; the report with both videos side by side and the step table; past audits). StepPanel gains an optional `inputs` slot. The mock answers the `audit` preview and its audit job carries the file name and worker like the backend. Deleted: LegacySkillTabs, the v1 Overview/Twin/SOP/Answer/Verify tabs, the unrouted SkillDetail page (also in ui's cut). |
| 2ffca41 | `e2e/skill-tabs.spec.ts` (6) and `e2e/settings.spec.ts` (6, in 6c22111); ui's pipeline and skills specs moved off the v1 views they said would go "until ui2 rebuilds them". |
| 5474f0b | Your question on Lessons: the one teal Continue is the lesson to pick up next; it now says "Up next". |

## Shared files touched (small, for ui)

`components/step/StepPanel.tsx` (+3 lines: optional `inputs`), `pages/Skill.tsx` (the two tabs and the count),
`pages/NewSkill.tsx` (consent text from `lib/consent.ts`), `lib/store.ts` (lesson language remembered),
`lib/api/types.ts` (Health `data`, BoxStatus `ps_command`, optional), `lib/mock/{server,state,pipeline2}.ts`
(health/box fields, audit preview, the audit job's command), `e2e/{pipeline,skills}.spec.ts`.

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui2/web
npm run typecheck && npm run lint && npm test && npm run build      # vitest 57/57
grep -l 'mockFetch\|tacit.mock\|page-primitives' dist/assets/*.js | wc -l; grep -rl fonts.googleapis dist/ | wc -l   # 0, 0
npx playwright test --project=smoke                                   # 114, incl. settings 6, skill-tabs 6, lessons 18
```

Results at 412c874 (after merging ui's slice 4): typecheck and lint exit 0; vitest 57/57; build green; dist 0 and
0, and the Skill page chunk has no static import of three.js; mock smoke **114/114**
(log `evidence/ui2/slice2/e2e.txt`), with axe light and dark on every Settings tab, the Lesson tab with an answer
form open and the Audit tab with a file chosen. (I ran Playwright through an untracked config on :5739, since the
shared config reuses any server on :5719; it is kept outside the worktree now.)

Real backend: my scratch app on :18721 (main's backend at c13292a, its own `TACIT_HOME` from copies of qa's
real-model skills, `TACIT_SEED=0`, the lead's models called read-only). Settings showed the real data directory and
`tt model ps`; the Lesson tab counted 6 drafted whys on an uploaded skill; the audit preview rendered
`tt tacit audit run sk_44d07d71 jars-run.mp4 --worker 'QA Worker'` and the real audit job ran exactly that command
(decode 3.6 s, perceive 24.6 s, align 0.3 s, report 2.0 s). Screenshots in `evidence/ui2/slice2/real/`.

Evidence: `evidence/ui2/slice2/*.png` (every view light and dark), self-review `evidence/ui2/slice2/review.md`.

## Findings for others

- app (real models): the audit narrative can contradict its step table: aud_79b09cc7 on sk_44d07d71 (scratch copy)
  has 6 done and 0 out of order, and the narrative says a step "is out of order".
- qa: `flows.spec.ts` still drives v1 skill-page ids (`steps-list`, `tab-sop`, `sop-panel`, `tab-verify`). New:
  `lesson-step-N`, `lesson-why-N`, `lesson-sop`, `answer-open-N`/`answer-text-N`/`answer-save-N`, `step-audit`,
  `step-audit-run`, `audit-report`, `audit-steps`, `settings-*`.

## Left on the card

PERSONAS / `X-Tacit-User` (lib/store.ts, lib/api/client.ts, queries) and the exchange client, queries and mock:
main still has the exchange pages that import them, so they go once ui's slice 4 cut is on main (lead, 21:40).
