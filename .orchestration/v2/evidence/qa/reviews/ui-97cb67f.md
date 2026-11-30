# Design review: v2/ui @ 97cb67f (Skills, Skill → Pipeline, Runs) — QA

Method as before (`review-ui.sh v2/ui`: the commit exported, its mock on :5729, QA's `web/e2e/v2`, light and
dark, 1440/1024/390). Shots: `evidence/qa/pw/review-97cb67f-mock/shots/`. After fixing four of QA's own
test assumptions (below), every check of the rebuilt pages passes in both themes; what still fails is New
skill (not rebuilt yet), Lessons (ui2) and Settings' Box/Data tabs (ui2).

## Passes

- **Skills** (§9): TT Studio table, search, status chips with counts, pipeline dots whose accessible name
  states the steps, the 3D check, the robot score as k/n, the "…" menu; empty state with action and command.
- **Skill → Pipeline** (§9, §10): seven step panels from the backend, the box in one line, Run remaining
  steps; every state reads in words; a waiting step says what it needs; each command copies on localhost and
  over plain HTTP. Results (`skill-results-1440.png`): task check per split with intervals; dataset with
  generator success and LeRobot validation; loss by step on a log axis with a seed band; simulated validation
  per checkpoint with Wilson whiskers and the kept one marked; evaluation k/n with its 95% interval, the
  robot-ready verdict on the lower bound (DECISIONS 7), the scripted baseline, the paired difference and
  McNemar p, failure reasons; charts carry text alternatives and a table of every value. Axe clean.
- **Runs** (§9): every job with step tag, skill, status, the exact command with copy, started, took, where,
  View log; filters by step and status; `?job=` opens the log modal. The sidebar Runs dot (finding 5) and the
  empty state with action and command (finding 6) are fixed.
- Keyboard walk (New skill → skill → expand → copy → log) passes.

## Findings

1. **Runs: a running job's "Took" is not its elapsed time.** `runs-1440.png` (dark): the job started
   19:39 and still running reads "619ms". Show the elapsed time (ticking) or nothing until it ends.
2. **Wording, accepted by QA, for the record:** Runs says "Took" and "Where" where §9 says "Duration" and
   "Chips"; same content, plainer words. Commands now wrap between words instead of scrolling (94c9248),
   a deviation from §10.5 ("one logical line… scroll"); copying stays exact (QA's copy checks pass), so QA
   suggests the lead accept it in DECISIONS.

## For robot (seen while checking the pipeline states on the real backend)

A skill that has not been processed yet offers `task` and `dataset` as runnable, and a task check on it
"succeeds" (4/4) on a placeholder program, `pick part → place tray`, that has nothing to do with the
expert's video. The robot steps should wait for step 01 ("Needs: 01 Turn the video into a skill"), or at
least label a placeholder program as one.

## QA's own test fixes (not findings)

A waiting or done step folds its command until expanded; "Waiting for output…" in a log is not the Waiting
state; a panel has two status regions (its state and the copy feedback); the Skills Robot column fills in
after the rows. The checks now handle each.
