# History cleanup (DECISIONS 24), 2026-11-30T23:51:41Z

Every card was done or paused (only the supervisor and the lead ran). The lead removed
`.orchestration/v2/evidence/qa/regress/20261130T172526Z/` (a qa run's copied web build and Playwright traces,
committed by the lead's state commit 76d9b77 and deleted from the tree later) from the history of every branch and
tag.

| | Before | After |
|---|---|---|
| objects under the path, reachable | 1,948 | 0 |
| `size-pack` | 514.29 MiB | 270.33 MiB |
| `.git` on disk | 545 MB | 273 MB |
| tip trees of main, v2/app, v2/qa, v2/robot, v2/ui, v2/ui-e2e-port, v2/ui2, v1.0.0, v2.0.0b1 | | identical (compared tree by tree) |

- Command: `uvx git-filter-repo --path .orchestration/v2/evidence/qa/regress/20261130T172526Z/ --invert-paths --force`
  (645 commits parsed, about 2 s). The pack also lost older unreachable objects (the traces removed at a2e996e).
- Backup first: `/home/jashan/tacit-backup-20261130T2351Z.bundle` (`git bundle verify`: complete history; 18 refs; 346.9 MB).
  Restore with `git clone <bundle>` if anything is missing.
- filter-repo removes `origin`; it was added back with the same URL. Nothing was fetched or pushed.
- `origin/main` (228c2d9, v1 on GitHub) predates the path, so its sha and the `v1.0.0` tag are unchanged and it
  is still an ancestor of main: a later push of main is a fast-forward.
- Every sha after 76d9b77 changed. Old -> new for every commit: `history-commit-map.txt` next to this file (e.g.
  76d9b77 -> 61e17d6, release 3bdf2bc -> 2487587, main 31398d5 -> 5a87108). Evidence and messages written before
  this point use the old shas.
- Every card worktree is clean on its rewritten branch; the other session's scratch worktree (detached) was moved by
  filter-repo to the rewritten commit (e4e9ea8 -> 4717b86).
