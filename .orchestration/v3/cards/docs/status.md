# Status: docs

State: done
Updated: 2026-12-14 20:29 UTC

## Works

Round 2 (U7) done (lead 20:29Z). On main as `9ff9093` Merge docs round 2 and `77d8ca4` the API.md line (SHAs after
D48's rewrite), both in the v2.1.0b2 tag. Verified on v2.1.0b2 from bash -l with nothing set (20:28Z, D47):
every command the changed docs show matches, and the guarded demo up started nothing
(`evidence/docs/r2/r2-walk-plain.txt`, `r2-demo-up-plain.txt`). Evidence has no host name or address (D48,
`evidence/docs/r2/scrub.py`). Handoff: cards/docs/handoff.md (Final). Ticket notes 673/675/676/677/679/687 updated.

## Next

Nothing. The old v3/docs takes no more commits; any follow-up branches fresh from main.

## Blockers

None.

## For the lead

Follow-ups (STATUS): six quoted version strings read `2.1.0b1 (15b5f50)` (GUIDE.md:32, first-steps.md:19,
demo.md:69/103/142/151); docs/API.md renders example commands as `tt tacit …`; demo up's `Next:` prints the sample's
full /home path (onboard); docs/TESTING.md keeps old names. `evidence/docs/r2/` is still untracked (yours to commit
with the final state).

## Needs the user

Push and publish (687.3); review the blog draft (687.4).
