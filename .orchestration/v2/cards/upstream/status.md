# Status: upstream
State: done
Updated: 2026-12-01T18:17:33+00:00

## Works
- Step 1: tt-cohost PR #1 merged → main 394f45d.
- Step 2: speech r4 on tt-model main + tt-cohost, byte-identical to r3 on chip 1, published (Hub c9c8ebc; r3 d4c8124).
- Step 3: vision built by tt-model package on tt-cohost, identical on chip 0; Tacit v2.0.0b2 = 19d170e tagged and pushed
  with main (now 83d81e4 + STATUS).
- Step 4: tt-cli #139 → tt-model d121c50, #140/#141 → Tacit 19d170e, integration re-merged, suites green apart from the
  2 known /tmp/.env tests, pushed ff, PR bodies and TESTING.md updated.
- Step 5: cold tt launch tacit on the new runtime with no override passed (213 s), already-running, tt model ps, skill
  ingest, tt launch stop. Fixed a #141 bug it found (2c94a13). Evidence: evidence/upstream/, handoff.md.

## Next
Nothing; card done.

## Blockers

## For the lead
env.sh no longer forces the 4986b0f tt-model or the local supplement (and unsets them). Chip 2 is wedged (below).

## Needs the user
- Chip 2: after the llm's stop/restart its FW init failed; `tt device reset 2 -y` (sudo tt-smi -r 2) is stuck in D state
  since 17:46Z and chip 2's sysfs does not read. Not retried, no reboot (shared box, planner's instruction). Decide on a
  power cycle / KMD reload; then `tt launch tacit -y` brings back the llm and the app.
- Boxes that pulled speech r3 must run `tt model pull jashansinghTT/cohost-speech-blackhole --bundle` once (tt-model
  serves the installed revision and fails on r3's manifest). Consider asking tt-model to detect this, or pinning hub
  revisions in Tacit's recipe.
- Merge order: tt-cli #139 before #140/#141. Publishing the vision bundle stays your decision (non-commercial models).
