# Handoff: docs (DEVSTACK-687 and the docs rows of 679, 680, 684, 685, 686, 706) — done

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
