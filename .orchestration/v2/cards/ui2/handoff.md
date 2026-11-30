# Handoff: ui2, slice 3 (the last of the v1 demo layer) and the card

Merge **e4dd88c** on branch `v2/ui2` (`~/tacit-wt/v2-ui2`; the worktree is clean and equals that commit). It is
b1d64a7 plus a merge of main 1376045, which brought only `.orchestration/` and `STATUS.md` (no code: `git diff
b1d64a7 e4dd88c -- web backend sim` is empty), so `git merge --no-ff v2/ui2` on main is clean. Web only.

## What is in it

| Commit | What |
|---|---|
| b1d64a7 | Removes what you left to this card (21:13, 21:21) now that ui's cut is on main: PERSONAS and the tour state (`lib/store.ts` keeps only the lesson language), `setApiUser`/`getApiUser` and the `X-Tacit-User` header (`lib/api/client.ts`), the exchange API, types, queries and the normalizer's `listing_id`/`listed`, the exchange mock routes and seeds (listings, library, earnings), and the v1 lesson API that the rebuilt Lessons do not use. `e2e/learn.setup.ts` stops sending the header. App.tsx keeps the redirects for old exchange links (brief 8.3). |

Why dropping the header is safe: the backend's fallback for a missing `X-Tacit-User` is `u_maria`, the persona the
client sent by default; skill creation keeps that default, and lesson sessions carry the trainee's name (the player
asks for one before it saves anything). The exchange routes on the backend stay, unused, as CONTRACT 4 says.

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui2/web
npm run typecheck && npm run lint && npm test && npm run build      # vitest 57/57
grep -l 'mockFetch\|tacit.mock\|page-primitives' dist/assets/*.js | wc -l; grep -rl fonts.googleapis dist/ | wc -l   # 0, 0
grep -l 'X-Tacit-User\|exchange/listings' dist/assets/*.js | wc -l   # 0
npx playwright test --project=smoke                                   # 114
```

Results at b1d64a7 (same code as e4dd88c): typecheck and lint exit 0; vitest 57/57; build green; dist 0, 0 and 0;
mock smoke **114/114** with axe light and dark (log `evidence/ui2/slice3-e2e.txt`).

## The card

With slices 1 (c27a157), 2 (aaabea3) and this one, the card's merge gate is met: checklist steps 11 and 12 (Lessons
with Progress, the Lesson player, Skill → Lesson, Skill → Audit, Settings) on Vesper; typecheck, lint, build, mock
e2e and axe green in both themes; screenshots and self-reviews in `evidence/ui2/slice1/` and `slice2/` (real-backend
runs in `real/` and `slice2/real/`); the old Learn, Lesson and Team pages, their v1 tabs, the Reflex glove, intro
music, certificate art, personas and the exchange client replaced or removed, with the redirects kept.
