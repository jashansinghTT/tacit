# Status: lead

State: running
Updated: 2026-12-10 17:56 UTC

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

## Next

Check policy's N1.7 stop: are the stuck tt-smi (3874519 3950306 3955044 4000019) gone? If not, Needs you (driver reset
or reboot). Review whatever reaches `review`. Refresh cli's integration build after each merge. Enable `data` when cli
is done, `qa` after core's first merge, `docs` after policy and train each have a slice on main.

## Blockers

None for the lead. Box: chip opens block in the driver (v3 D17) until the cause is found.
