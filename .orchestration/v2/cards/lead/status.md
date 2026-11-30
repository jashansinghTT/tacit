# Status: lead
State: running
Updated: 2026-11-30T17:40:00+00:00

## Works
- Five workers live in tmux `tacit-v2` (cli, app, robot, ui, qa); supervisor up (with the planner's
  fix that resumes a merged card left in review, committed 48dd2da; LEAD.md step 2 in 2fb75f1).
- Merged app: slice 1 (77a1fb3), slice 2 (32dd9a1), TACIT_FAULT + sturdy robot steps (89a3e98).
  On main: backend 98, sim 37+2 skipped, web typecheck and lint clean.
- Decisions 14-19 (seams, release commits for web/dist, host_load, TACIT_FAULT, three more verbs,
  explicit TACIT_URL first). Cards told after each merge.
- Bring-up through tt (cli): vision, speech, llm ready; gr00t booting.

## Next
- Review app's next slice (release.sh, pinned vision build, tt contract), robot M1, ui shell and
  primitives (then enable ui2).
- Take the chips from `cli` once all four groups answer; grant hardware windows (H0 for cli,
  `tacit up`/`down` for app).

## Blockers
None.

## For the lead

## Needs the user
None yet.
