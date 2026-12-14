# qa's real-app run, 22:23-22:28 UTC (chip 3 slot from the lead, "qa go" 22:22Z)

- tests/e2e/v3 through the team's tt (TT-Robotics 97113de), API on qa's :8760 (main f697b1b): 45 passed, 3 opt-in
  skipped (`qa-fwd-2223.txt`).
- web/e2e/v3 on :8760, light and dark: 24/24 (`qa-pw-v3-2227.txt`, `v3-results.json`). An earlier run in the slot had
  one light-theme axe color-contrast hit on the Serve dialog's note, measured while the dialog faded in; with
  `settle()` before axe (e241236) the dialog tests pass 18/18 on three repeats (`qa-pw-v3-settle.txt`).
- web/e2e/v2 read-only specs (shell, pages, design, keyboard, lessons, primitives, skilltabs) on the real reference app
  :8711 (served by the team's tt since core's F12 fix): 82 passed, 10 skipped (real-data or opt-in), 2 failed, both the
  stale "Open Box" expectation in the keyboard check (ui cded7e3 gives Robotics pages a models menu with "Open
  Models"); fixed in 518256b, re-run 2/2 (`qa-pw-v2-2225.txt`, `qa-pw-v2-kb.txt`, `v2-results.json`).
- F12 confirmed fixed live (the reference app's pages render). F11: `running.py:139` "warming up on the chip" and a
  test on main; not observable live without a co-host boot.
