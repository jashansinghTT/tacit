# Status: onboard

State: done
Updated: 2026-12-14 19:48 UTC

## Works

- Slice 1 (c8bb2d0, main cc010f6) and slice 2 (324777b, main 6a25f22) merged exactly as reviewed. `tt robotics` alone
  prints the first screen (what runs, the app that answers, the `ssh -L` line over SSH, three commands to try, an old home
  when one is here); `--json` = GET /api/robotics/first; `demo ingest`, Next lines naming `demo run SKILL --preset quick`
  and `demo ingest`; `ui`/`demo open`/`demo up` end with the same address line.
- Last suites (324777b): backend 647 passed, 1 skipped; contract 99; lead's gate on main+324777b: backend 648/1,
  contract 99, tree clean. Human passes: `evidence/onboard/U4-U5-human.md`, `slice2-human.md`.
- v3/onboard is at main 6a25f22, clean.

## Next

Nothing on this card (handoff.md, "Card done"). Others: docs (U7), ui (`try` on Models, Skills.tsx), qa (U walk,
new-skill.qa.ts:26).

## Blockers

None.

## For the lead

- The `· 1 steps ·` nit (cli/verbs.py `_skill_ready`) went to core with qa's preflight nit (lead 19:48Z).
- Evidence `u4-human*.txt`, `s2-human.txt`, `U4-U5-human.md` show this box's and the SSH client's internal addresses.

## Needs the user

Nothing.
