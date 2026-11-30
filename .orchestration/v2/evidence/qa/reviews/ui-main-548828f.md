# Design review: ui slice 3 on main 548828f (Skills, Skill → Pipeline, New skill, Runs) — QA

Mock: QA's `web/e2e/v2` in `regress/20261130T213144Z` (light and dark, 1440/1024/390): **88 passed**, 4 failed,
14 skipped. The 4 failures are ui2's scope only (the Lessons route and Settings' Box and Data tabs). Real stack:
see RESULTS.md (H9 on main).

- **New skill** (§9, DECISIONS 32): source as three choice cards, a dashed dropzone, Name (optional) with its
  helper, Expert, the brief's consent sentence, the backend-rendered command
  (`tt tacit skill ingest sort.mp4 --title 'Kit bracket set' --expert 'Maria Chen' --consent`) with "Same as
  pressing Start", and one full-width primary Start; a single centred 960px column. Passes.
- **Skills, Skill → Pipeline, Runs**: as reviewed at 97cb67f; unchanged findings: Runs' "Took" for a running
  job; the Runs link's name; a failure right after Retry is not announced as an alert (RESULTS.md 21:16Z).

Rubric: I1 is 6 of 7 routes rebuilt (Lessons is ui2's); I2 still ships `bg/*.mp4` from the cut landing page.
