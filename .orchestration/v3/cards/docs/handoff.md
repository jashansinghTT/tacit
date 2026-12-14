# Handoff: docs, round 2 (U7: every user doc from a plain shell) — done

Updated 2026-12-14 20:29 UTC. Merged: main `9ff9093` (docs round 2) and `77d8ca4` (API.md), SHAs after D48's rewrite; the old
`v3/docs` takes no more commits. Both are in the v2.1.0b2 tag; verified on it with nothing set (D47).
Nothing pushed.

## What changed (13 commits and one merge of main, over main 6a25f22)

- `docs/robotics/GUIDE.md`: "Start here: `tt robotics`" with the real first screen (and when it adds the other-home
  and old-home lines); how to get the command until tt-cli ships it (a checkout's `.venv/bin/tt-robotics`, whose home
  is the checkout); the stage table and walkthrough table name `home`; one home `~/.tt-robotics` and `home migrate`.
- `first-steps.md`: step 0 is the first screen; step 2 is serve's preflight as real output (my refusal on chip 3 through
  `tt robotics`, 19:36Z, docker unchanged; core's 19:21Z stop and the serve whose preflight picked chip 3 / port 20000,
  quoted with the lead's OK); the dry run that now refuses is gone; serve's reference rows match `--help`.
- `demo.md`: `demo open` and `ui` with the `ssh -L` line (only over SSH); a section "The home: which one, which app"
  (`home`, another home's app, `ui --replace`, `home migrate`, all real output); the current `demo status`; `demo up`
  requoted from a guarded run (19:53Z, started nothing) with its `ssh -L` and `Next:` lines; `demo ingest` / `demo run`
  as the verbs to start with.
- `README.md` quick start opens with `tt robotics`; `docs/DEMO.md` and `OVERVIEW.md` say `demo ingest`; `OVERVIEW.md`
  and `LIFECYCLE.md` name the home before the variable and no longer say an old `~/.tacit` is used; `run.md` explains
  status's other-home line.
- `CONTRIBUTING.md`: the install runs `.venv/bin/tt-robotics demo setup` (was the old `setup`; qa); `docs/API.md:343`
  names `demo setup` too.
- `backend/tests/test_docs_help.py` (27): a flag quoted in backticks in real output (`ui --replace`) is read as the flag.

## Checked

Backend 647 passed / 2 skipped, contract 99, `git status` clean after both (`evidence/docs/r2/suite-*.txt`). Every
command the changed docs show re-run from `bash -l` through the team's tt with main's build and the installed home
(`r2-walk.txt` 19:42Z, `r2-walk-2.txt` 19:49Z on the merged build): all match. No live user, IP or home path in the
docs (`you@192.0.2.10`, `/home/you`, `~/tt-robotics`). Evidence index: `evidence/docs/r2/README.md`.

## For qa (U7 walk)

GUIDE "Start here", first-steps steps 0 and 2 (the refusal; the stop/serve part only in a chip-3 window), demo.md
"Open it", "The home", "See what it runs", README quick start: from a plain `bash -l`, no `TT_ROBOTICS_*` variable.

## Left

- Verified after the rebuild (20:28Z, v2.1.0b2, nothing set): every command matches; the guarded `demo up` started
  nothing. Follow-up: six quoted version strings still read `2.1.0b1 (15b5f50)` (GUIDE.md:32, first-steps.md:19,
  demo.md:69/103/142/151).
- Follow-ups, not this round: demo up's `Next:` prints the sample's full path (`/home/<user>/…`), not `~/…`
  (onboard's call); `docs/API.md` still renders its example commands as `tt tacit …` (17 lines; the contract's owner); `docs/TESTING.md` still shows `tt tacit …` lines under its old-names note (a developer doc,
  outside U7).
- Ticket notes 673, 675, 676, 677, 679, 687 have a round-2 section.

## Final

- U7 done: every user doc works from a plain shell on v2.1.0b2 (20:28 UTC, nothing set; `evidence/docs/r2/r2-walk-plain.txt`,
  `r2-demo-up-plain.txt`). The lead set the card done at 20:29 UTC.
- Follow-ups (STATUS, not before the release; main's docs stay as tagged): six quoted version strings read
  `2.1.0b1 (15b5f50)` (GUIDE.md:32, first-steps.md:19, demo.md:69/103/142/151); `docs/API.md` renders example commands
  as `tt tacit …`; demo up's `Next:` prints the sample's full `/home/<user>/…` path; `docs/TESTING.md` keeps old names.
- Evidence carries no host name or address (D48): `evidence/docs/r2/scrub.py`, used by every `r2-*.sh`.
- Nothing pushed. Needs the user: push and publish (687.3), review the blog draft (687.4).

---

# Round 1 handoff: docs (DEVSTACK-687 and the docs rows of 679, 680, 684, 685, 686, 706) — done

Updated 2026-12-10 23:15 UTC. Everything is on TT-Robotics `main` (last docs merge 944a638 = v3/docs e8af852).
Nothing pushed.

## What shipped

- `docs/robotics/GUIDE.md`: what `tt robotics` is for and for whom, the stages in the order of use, what runs where,
  honest limits (GR00T stalls at load here, X-VLA through the adapter, one-chip training and --take-chips, a MuJoCo loop
  is a smoke test unless --task-check, no VLA fine-tuning until Q1 2027, shared-box numbers), where things are kept;
  paths are shown for the default home `~/.tt-robotics`.
- Walkthroughs, each with one reference section per command (its help's first paragraph and every option):
  `first-steps.md` (list, serve, spec, check, bench; the serve and stop of X-VLA run by docs in the lead's chip-3 slot),
  `bench.md`, `run.md`, `stacks.md`, `train.md` (incl. --take-chips/--restore from train's window), `sim.md`
  (`sim MODEL` on the CPU reference server, X-VLA's refusal, checkpoint playback, env bridge on loopback, Isaac runbook),
  `datasets.md`, `finetune.md`, `demo.md`; `blog-draft.md`.
- `README.md` led by the tt robotics command table and the reference-app statement (non-commercial models named);
  `CONTRIBUTING.md` (which repository, where each command's code lives, adding a policy on the contract);
  `docs/DEMO.md`, `OVERVIEW.md`, `SPEC.md` without dead `tt tacit`/`tt launch tacit` commands or removed paths.
- `backend/tests/test_docs_help.py` (26): every command's --help and its walkthrough agree both ways; every
  `tt robotics …` line in the user docs is real. It caught train slice 2's new options before merge.

## Acceptance (ACCEPTANCE.md)

PASS: 679.4 and 687.1 (qa walked demo.md cold and first-steps.md as written, 22:49-23:04Z, `evidence/qa/687-679.md`;
two gaps in first-steps fixed after: how to free a chip, a ready observation), 680.6, 684.5, 686.4 (as far as it runs), 687.2, 687.4, 706.3 (README part); 685.4 PASS for
MuJoCo (Isaac Sim NOT RUN: no NVIDIA GPU); 687.3 PASS in the repo and the forwarder branch, publishing NOT RUN: Needs the
user (push). qa F7 and F13 (docs) fixed.

## Evidence

`evidence/docs/walkthroughs.md` (how every run was made, what is quoted from other cards and why, the DoD rows), the
scripts `w*.sh` and transcripts `w*.txt`, the full pass `pass/`, `verification-loop.md`, `suite-*.txt`.
Ticket notes for all 16 tickets: `.orchestration/v3/tickets/DEVSTACK-*.md`.

## For whoever touches the docs next

- A new or renamed option fails test_docs_help until its walkthrough's reference table has it: add it there with
  real output from the box.
- Needs the user: review the blog draft; push (publishes the docs and the contribution guide).
