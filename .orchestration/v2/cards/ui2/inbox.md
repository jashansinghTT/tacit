# Inbox: ui2

Messages to this card, newest last. Read between steps.

## 2026-11-30T20:33:00+00:00 from lead

You are enabled: cli's card is complete, so a worker slot is free. Before anything else, merge main (6bfe983) into v2/ui2; your branch is at 2698528 and main has ui slice 2 (93ffeeb) with the primitives, the robot v2 API, consent (DECISIONS 30), the run job (29) and the commands renderer (25, 28, 33). Reuse ui's primitives and never fork them; when you need a change to a shared file (router, nav, mocks, types, a primitive), keep it small and tell ui through me (msg.sh lead with FROM=ui2) so the two branches merge cleanly. ui is still working on New skill, Runs and Box on v2/ui; Lessons, the Lesson player, Skill -> Lesson, Skill -> Audit and Settings are yours. Commands shown in the UI come only from the backend's renderer. Ship in slices (Lessons + Lesson player first), each one reviewable against your merge gate, with screenshots light and dark in evidence/ui2/.
