# Status: lead

State: running
Updated: 2026-12-10 18:19 UTC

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
- policy (18:05 UTC): N1.7 stop evidence in `evidence/policy/chip3-n17-stop.log` and `bundles-on-qb2.md`; GR00T N1.6
  serving on chip 3 since 18:01 UTC (`--device-id 3`, image loaded, weights at ~10 MB/s); slice 1 committed on
  v3/policy (d787916, 7ae014b, fa0f7c4), tests so far on a borrowed interpreter. Chip 3 not lent to train until
  policy's first hardware result. D19's bandwidth note corrected (Hub fast, PyPI slow).
- Loop iteration (18:07 UTC): ui's IA review. Read ia.md and handoff, diff is web/ only (34 files), drove the mock in
  Chromium myself (light, dark, Serve dialog, /skills; 0 console errors). IA approved as v3 D21; fixes asked: mock
  verified flags and RLDX rows as on this box, `catalog.command`, the Running table's right edge at 1400 px. Merge
  after core's slice 1. ui set back to running. ui's API needs (stacks, status, serve errors, logs) relayed to core.
  ACCEPTANCE 675.2 names the six robotics bundles. Nudged core and policy to update status.md.
- policy's CONTRACT 2, 3, 5 edits (18:14 UTC, built through 6e883e7: client, contract validation, Spec/CheckResult/
  BenchResult shapes, /spec /check /bench API) reviewed and committed; relayed to train (sim), ui (step 2 tabs), data
  (inbox, for when it starts) and core (POST /check and /bench need `jobs.run_command(argv, kind)`, 501 until then).
  GR00T N1.6 on chip 3 CPU-bound in "Loading pipeline" since 18:06:48; policy stops it through tt at ~18:27 if still
  loading.
- policy asked for dmesg on chip 3 (18:15 UTC): nothing since the 17:57:03 re-init; the one pin failure (17:56:58) was
  N1.7's teardown; no reboot indicated. v3 D22: if N1.6 has not moved by ~18:27 UTC, stop it, then X-VLA before N1.5
  (the three GR00T versions share one server). A py-spy look at the stalled process was denied by the permission
  classifier; not pursued.
- ui f368944 (18:17 UTC, catalog in core's Listing shape): fine; still open from D21: mock verified flags and RLDX
  rows, the Running table's right edge. ui set back to running; it asks for review again once core's list is on main.
- cli (18:18 UTC): branch suite 2100 passed, 11 skipped, 1 deselected; staging waits on PyPI. v3 D23: keep one install
  (`tt-robotics[robot]`), make the first use say what it installs and show progress.
- train (18:18 UTC): step 1 done (tt_rsl_rl 69b06dc installed by `train`, CPU cartpole 100 it in 21.7 s, Ctrl-C exit 130
  with checkpoint; holders from /proc/driver/tenstorrent/N/pids). v3 D24: chip 3 lent to train after policy stops N1.6
  (~18:27) until 19:00 UTC at the latest, then back to policy for X-VLA (pulled meanwhile).

## Next

Review whatever reaches `review` (cli's forwarder and core's layout first). Lend chip 3 to train when it asks, if
policy's pull is still running. Refresh cli's integration build after the first code merge. Enable `data` when cli is
done, `qa` after core's first merge, `docs` after policy and train each have a slice on main.

## Blockers

None.
