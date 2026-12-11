# Status: data

State: done
Updated: 2026-12-10 23:50 UTC

## Works

- Slice 1 merged (ca88326): `tt robotics dataset validate` (LeRobot v3.0/v2.1 with GR00T's modality.json, ROS 2
  MCAP; against a served policy or a spec on disk; --map), `dataset convert` (ROS 2 <-> LeRobot v3.0/v2.1),
  `finetune` (job shape, chips.claim, exit 7 with the reason and the hardware estimate), API POST /dataset/validate,
  /dataset/convert, GET+POST /finetune. Evidence: evidence/data/686-human.md, verification-loop.md,
  handoff-slice1.md.
- Slice 2 merged (f4f3f6f = v3/data 0f0b6df): the lead's two nits, and what real datasets exposed (LeRobot's
  unnamed task index, bookkeeping as notes, --map suggestions, AV1 video cameras decoded, empty instructions kept).
  Lead's gate: backend 514/2, contract 92, sim 179/6; lead's pass evidence/lead/data2-pass.txt. Evidence:
  evidence/data/686-slice2-human.md, finetune-backends.md, handoff.md.
- ACCEPTANCE (lead): 686.1 PASS, 686.2 NOT RUN (no VLA fine-tuning framework, Q1 2027; exit 7), 686.3 PASS in the
  command. 686.4 (walkthrough) is docs', 686.UI (Datasets page on this API) is ui's.
- Worktree ~/tacit-wt/v3-data fast-forwarded to main f4f3f6f, clean. Scratch outputs removed; the three real datasets
  downloaded for slice 2 stay in /tmp/claude-1002/hub (pusht, svla_so101_pickplace, droid_sample; ~100 MB) for docs
  and qa to reuse.

## Next

Nothing: the card is done; docs takes the slot. Reachable by message for follow-ups.

## Blockers

None. No chip windows are open: qa's final-pass window ended 23:50Z (demo stack back from the demo home on release
2.1.0b1: vision chip 0 21000-21003, speech chip 1 21010-21012, gpt-oss chip 2 21020/v1, the reference app on :8711);
X-VLA on chip 3 (:20000) was not touched. Data ran nothing during any window; the merged build was checked read-only
against the served X-VLA at 21:40Z (evidence/data/686-slice2-human.md, addendum).

## For the lead

- Open asks to others (not blocking): core's run_command keeping a failed command's JSON as job.result; policy's
  numeric frame-size bounds in Spec.cameras (additive).
- Noted, no change: with no close name the card's --map hint keeps a literal KEY placeholder as a template.

## Needs the user

Nothing (686.2: a VLA fine-tuning framework is Hyunggi Chang's, Q1 2027).
