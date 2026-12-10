# Status: lead

State: running
Updated: 2026-12-10 18:02 UTC

## Works

- Loop iteration 1 (17:33 UTC): team live in tmux `tt-robotics-v3` since 17:32 UTC, STATUS.md v3 section (adcd0e9).
- cli's forwarder contract accepted as v3 D16, in CONTRACT 1 (0d0aaaf).
- core's pipeline_tag report (17:47 UTC) and "slow network": `tt model list` hangs on a `tt-smi -s` that blocks in the
  driver opening a chip (state D; 4 stuck), not on the network (Hub 0.08 s); downloads are slow (~660 KB/s box-wide).
  Decided v3 D17 (never open a chip to look; sysfs; `--hw`/`--device` to tt), D18 (pipeline_tag in tt incl. the four
  curated robotics rows; strict filter, labelled fallback for an older tt), D19 (policy stops GR00T N1.7 now; one pull
  at a time). Messaged core, cli, policy, train, ui.
- policy's merge-collision questions (17:48 UTC): v3 D20, `cli/__init__.py` is core's and registers every planned module
  by name; `robotics/__init__.py` has agreed first bytes (037914b). Told policy, core, train.
- core's tt-smi report (17:55 UTC) confirms v3 D17; its fix (`--hw p300x2` from sysfs) checked by the lead: 0.6 s, 94
  rows, the p150 robotics bundles included. D18 amended: six curated bundles are tagged robotics on the Hub (adds
  RLDX-1-PT and RLDX-1-PT-IMG) (99fdf24). Told cli and core (also: dedupe cached rows, verified badge test).
- cli's D18 commit 3e4f64c reviewed for scope (18:02 UTC): fine. The blocked chip opens are gone: policy stopped GR00T
  N1.7, chip 3 re-initialised 17:57:03 UTC, no tt-smi left. Cause added to cli's issue draft
  (`tickets/tt-cli-smi-timeout.md`). Chip 3 free; offered to train while policy's pull runs.
- core's CONTRACT 1-3 edits (18:02 UTC: panels and verb order, demo group and aliases, renderer, list shape with
  `catalog`, `device_config()` from sysfs, `tools.tt()`, router discovery so no card edits app.py) reviewed and
  committed (d583d2f); router rule folded into v3 D20 and relayed to policy, train, ui. core's slice 1 (675) code is
  done, waiting on its venv for the gate.
- `.gitignore`'s `data/` rule had left the data card untracked; re-included cards/data and evidence/data (287323a).

## Next

Review whatever reaches `review` (cli's forwarder and core's layout first). Lend chip 3 to train when it asks, if
policy's pull is still running. Refresh cli's integration build after the first code merge. Enable `data` when cli is
done, `qa` after core's first merge, `docs` after policy and train each have a slice on main.

## Blockers

None.
