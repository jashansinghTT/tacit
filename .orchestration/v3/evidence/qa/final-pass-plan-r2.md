# qa's final pass on v2.1.0b2 (round 2): the runbook (written 2026-12-14, before the release)

Starts when the lead says: the local tag `v2.1.0b2` is cut, cli bumped tt-cli's pin, the team's tt is rebuilt and the
reference app restarted from the release on :8710 (D38). Every step from a plain `bash -l` + `source
~/tacit/.orchestration/v3/env.sh`, **no `TT_ROBOTICS_*` and no `TT_TOOL_BIN_TT_ROBOTICS`** (the installed tt only), the
inbox re-read before real-API steps, times from `date -u`, live addresses redacted, output into `evidence/qa/final-r2/`.

## A. Read-only, no window

1. `tt robotics --version` = 2.1.0b2 (the tag's commit); `tt robotics --help` panels (Reference app: demo, ui, home).
2. U4: `tt robotics` (first screen; with and without `SSH_CONNECTION`), `tt robotics --json`.
3. U1: `status`, `demo status`, `home`, `ui` name the release app on :8710 from `~/.tt-robotics` with no variable;
   `ui` starts nothing; one app on 8710-8729; no legacy notice.
4. U3: the preflight dry runs (a held chip, nothing asked) and GET `/serve/preflight` on :8710; docker unchanged.
5. U5: `demo ingest --help`, `demo run --help`; one `demo ingest` of a sample and `demo run SKILL --preset quick` in
   a scratch home with qa's own app (nothing in the user's home; the lead told first: it loads chips 0-2's models and
   the CPU).
6. U6: browser on http://127.0.0.1:8710 (light and dark): the Serve dialog shows the preflight before Start (the chip
   and port, or the holder and its stop command), Models' no-free-chip state, the New here panel; axe; no console
   errors. Plus `web/e2e/v3` (with the U6 tests) on the release app and the v2 read-only specs.
7. U7: `docs/robotics/` from the plain shell: GUIDE, first-steps read-only steps, demo.md read-only steps, the one
   line on getting `tt robotics`; every command shown exists (`--help`), no `TT_ROBOTICS_HOME` anywhere.
8. Suites through tt: `tests/e2e/v3` (QA_URL :8710, a CPU reference server for the sim tests), counts recorded.

## B. Only if the lead grants a window

- U3 with a real serve: none planned (core proved it on chip 3, D42). If the lead wants qa's own: chip 3, stop X-VLA,
  `tt robotics serve changh95/xvla-base-p150` with nothing asked (the preflight picks chip 3 and a port), then back on
  :20000 as before.

## C. Report

`evidence/qa/final-r2/README.md`: versions, counts, U1-U8 verdicts with evidence, findings; verdicts to the lead.
