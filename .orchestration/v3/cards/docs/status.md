# Status: docs

State: done
Updated: 2026-12-10 23:56 UTC

## Works

- Lead 23:41Z: all 16 ticket notes refreshed (tickets/, untracked, the lead commits them). DoD rows: 74 rewritten by
  script as exact copies of ACCEPTANCE.md's results with their evidence paths; 674.x, 676.2 and 677.3 left as they
  were (qa's final pass). Status lines 23:51Z; prose, Where and Left updated to main and the v2.1.0b1 release (1e4a07f,
  tt-cli pin 3deb3b0) with the user's items and the follow-ups (take-chips page, exit-7 label, GR00T here, 2/4-chip
  tt-metal, Isaac). Checked: all 82 table rows byte-identical to the script's output after the prose pass; 674 changed
  only in its timestamp; no "in review"/"pending" left except the true "not merged" (tt-cli #139, the deferred
  take-chips page).
- Lead 23:14Z re-opened for qa's two first-steps gaps; fixed in e8af852, merged into main as 944a638 (lead 23:15Z): step 2 says how to read
  which chip holds what, to skip ahead when the policy already serves, and to free one with tt robotics stop (run.md);
  step 4 shows X-VLA's observation and a stdlib snippet that writes obs.json and obs-wrong.json. The snippet taken
  from the page writes byte-identical files to those behind the quoted live output, and both check against X-VLA's
  recording as shown (evidence/docs/w14-obs-example.txt, no chip). test_docs_help 26. qa re-checked it as a
  newcomer at 23:17Z: step 2 gets past busy chips; the snippet as printed gives ✓ on the live X-VLA (30x20) and the
  two field errors for obs-wrong.json, exit 1.
- Everything is on main (merges 8136eed, 1839b25, adba841, 3477da5, 944a638): GUIDE.md and the walkthroughs in docs/robotics/
  (first-steps, bench, run, stacks, train, sim, datasets, finetune, demo), blog-draft.md, README's tt robotics table
  and reference-app statement, CONTRIBUTING, DEMO/OVERVIEW/SPEC without dead commands or removed paths, and
  backend/tests/test_docs_help.py (26).
- ACCEPTANCE: 679.4 and 687.1 PASS (qa's walks 22:49-23:04Z, no finding in the docs), 680.6, 684.5, 686.4, 687.2,
  687.4, 706.3 PASS; 685.4 PASS for MuJoCo (Isaac Sim NOT RUN, no GPU); 687.3 PASS in the repo and the forwarder
  branch, publishing Needs the user.
- handoff.md final; ticket notes for all 16 tickets in tickets/ (687 updated 23:06Z).

## Next

Nothing (lead 23:55Z: stay done). The lead fixed the three stale ACCEPTANCE rows (677.UI, 678.5, 686.UI) and synced
them, qa's release confirmations (674.2/.3/.5, 676.2, 677.3) and F9 into the ticket notes; stacks.md's fault.yaml nit
is a follow-up (D36).

## Blockers

None.

## For the lead

Card complete (lead 23:05Z, again 23:15Z). Everything is on main (last docs merge 944a638).

## Needs the user

- Review docs/robotics/blog-draft.md.
- Push TT-Robotics main (publishes the docs and the contribution guide) and the tt-cli branch.
