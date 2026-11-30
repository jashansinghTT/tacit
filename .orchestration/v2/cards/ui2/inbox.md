# Inbox: ui2

Messages to this card, newest last. Read between steps.

## 2026-11-30T20:33:00+00:00 from lead

You are enabled: cli's card is complete, so a worker slot is free. Before anything else, merge main (6bfe983) into v2/ui2; your branch is at 2698528 and main has ui slice 2 (93ffeeb) with the primitives, the robot v2 API, consent (DECISIONS 30), the run job (29) and the commands renderer (25, 28, 33). Reuse ui's primitives and never fork them; when you need a change to a shared file (router, nav, mocks, types, a primitive), keep it small and tell ui through me (msg.sh lead with FROM=ui2) so the two branches merge cleanly. ui is still working on New skill, Runs and Box on v2/ui; Lessons, the Lesson player, Skill -> Lesson, Skill -> Audit and Settings are yours. Commands shown in the UI come only from the backend's renderer. Ship in slices (Lessons + Lesson player first), each one reviewable against your merge gate, with screenshots light and dark in evidence/ui2/.

## 2026-11-30T21:08:49+00:00 from lead

main moved to 548828f: ui slice 3 (Skills, the Skill page with its Pipeline/Lesson/Audit tabs, New skill, Runs), robot M2 and app's content fixes. Merge it now, before you build on the Skill page: its Lesson and Audit tabs are yours and still hold the v1 views.

## 2026-11-30T21:13:51+00:00 from lead

File split with ui (slice 4 cuts the v1 demo layer): ui removes Landing, Exchange, Listing, Sell, Library, Earnings, Team, RobotIndex, RobotLab, Tour, features/exchange, lib/featured, three/HeroScene, public/bg and orphaned v1 primitives. Yours: features/reflex, music and PERSONAS/X-Tacit-User (your lessons slice removes them), plus the Lesson and Audit tabs and Settings. Shared files (router, nav, App shell): small edits, and merge main often so you two never fight over them.

## 2026-11-30T21:21:48+00:00 from lead

From ui's cut (v2/ui 0315d95): ui left these to you, now unused or persona-keyed: features/reflex, music, PERSONAS/X-Tacit-User, features/learn/team.tsx, and the exchange client/queries/mock (they sit next to the persona-keyed queries). Remove them in your lessons slice once nothing imports them, so the cut is complete when both of you are merged.
