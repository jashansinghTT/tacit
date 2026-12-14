# Status: docs

State: review
Updated: 2026-12-14 20:21 UTC

## Works

Round 2 (U7) is on main: `9ff9093` Merge docs round 2 and `77d8ca4` the API.md line (SHAs after D48's rewrite; lead's
gate: backend 652/2, contract 99, docs test 27, tree clean). The old v3/docs takes no more commits (D48); a new commit
would branch fresh from main.
- GUIDE / first-steps / README open with `tt robotics`; how to get it before tt-cli ships; serve's preflight as real
  output; demo.md: the home, `ui --replace`, `home migrate`, ssh -L lines, guarded `demo up` quote (19:53Z, nothing
  started), short verbs; DEMO / OVERVIEW / LIFECYCLE / run.md / CONTRIBUTING / API.md:343 updated.
- D48 (lead 20:17Z): evidence/docs carries no host name or address. `evidence/docs/r2/scrub.py` writes `<box>` for the
  host name, every `hostname -I` address and both SSH_CONNECTION ends (values read at run time, none stored). Scrubbed
  at 20:18Z: the six r2 transcripts (the box address in the ssh -L lines) and round 1's tracked `w2-run-read.txt` and
  `pass/w2-run-read.txt` (a Docker-bridge address in uvicorn's log, 32 lines). A grep for all of them over
  evidence/docs, cards/docs and tickets finds 0. Every `r2-*.sh` now pipes its own output through scrub.py (tested on
  r2-slice2.sh: 0 leaks, `jashan@<box>`).
- Ticket notes 673/675/676/677/679/687 point at main, not v3/docs.

## Next

v2.1.0b2 is cut (lead 20:21Z); waiting for the lead's word that cli has rebuilt the team's tt. Then, from bash -l with
nothing set (verification only, D47; output scrubbed by the scripts, D48):
`WALK_PLAIN=1 bash -l evidence/docs/r2/r2-walk.sh > …/r2-walk-plain.txt` and
`WALK_PLAIN=1 bash -l evidence/docs/r2/r2-demo-up.sh > …/r2-demo-up-plain.txt` (demo status first; demo up only if
vision, speech and llm are ready). Then qa's U7 walk.

## Blockers

None.

## For the lead

Two tracked files changed by the scrub need your commit: `evidence/docs/w2-run-read.txt` and
`evidence/docs/pass/w2-run-read.txt` (Docker-bridge address -> `<box>`); `evidence/docs/r2/` is new and untracked.
Follow-ups, not this round: docs/API.md still renders example commands as `tt tacit …`; demo up's `Next:` prints the
sample's full /home path (onboard); docs/TESTING.md keeps `tt tacit` lines under its old-names note.

## Needs the user

Nothing new.
