# qa's final pass on the release v2.1.0b2 (89faaab), 20:28-20:37 UTC 2026-12-14

Release: local tag `v2.1.0b2` → 89faaab (main ad4eb588 + the version + the built web). The team's tt (8f67ccb, cli's
rebuild) runs it: `tt robotics --version` = `tt-robotics 2.1.0b2 (89faaab)`. The reference app on :8710 runs 2.1.0b2 from
`~/.tt-robotics`; the models were untouched (chips 0-2 the reference stack, chip 3 X-VLA). Run per
`evidence/qa/final-pass-plan-r2.md`, from `env -i … bash -l` + `env.sh`: no `TT_ROBOTICS_*`, no `TT_TOOL_BIN_*` (the
installed tt only), except U5's `TT_ROBOTICS_HOME` for qa's scratch home (so nothing lands in the user's home). No chip
was served or stopped; no window was used. Host names and addresses are replaced by `<box>` / `<box-ip>`; the SSH check
uses RFC 5737 addresses; Playwright traces stayed outside `.orchestration/`.

| Row | What a new user gets on v2.1.0b2 | Verdict | Evidence |
|---|---|---|---|
| U1 | `status`, `demo status`, `home`: the app at http://127.0.0.1:8710, 2.1.0b2, "this home" (`~/.tt-robotics`); `ui`: "already running", starts nothing; one app listens on 8710-8729; no legacy notice | **PASS** | `A-walk.txt` §3 |
| U2 | not re-run (`home migrate` moved this box's home once); `home migrate --dry-run`: "Nothing to migrate: there is no ~/.tacit here." | core's evidence; dry run as documented | `A-walk.txt` §7 |
| U3 | `serve xvla --device-id 3 --dry-run`: "Chip 3 is held by xvla-base-p150 … Nothing was started", exit 1; `serve GR00T-N1.6 --dry-run`: "No free chip", every chip's holder with its stop command; chip and port both taken (R2-F1): both holders named, suggestion without `--port`; GET `/serve/preflight` on :8710 the same four holders; docker unchanged | **PASS** | `A-walk.txt` §4 |
| U4 | `tt robotics`: "TT-Robotics 2.1.0b2 (89faaab)", running by chip, the web app, three commands to try, 0.6 s; no `ssh -L` without SSH; with `SSH_CONNECTION` (RFC 5737) `ssh -L 8710:127.0.0.1:8710 <user>@198.51.100.20`; `--json` the contract's /first | **PASS** | `A-walk.txt` §2 |
| U5 | `demo ingest --help`, `demo run --help`, the long form `demo skill ingest --help` (exit 0); for real in qa's scratch home with qa's app from the release (:8760): `demo ingest vase.mp4` (the sample `demo setup` fetched) ready in 49 s, "Next: tt robotics demo run sk_… --preset quick"; `demo run sk_… --preset quick` task → dataset → train → eval in 69 s, exit 0, "Skill … is ready", "1 step", "Next: … export … · … deploy …"; every model still ready after | **PASS** (nit R2-F2) | `U5-run.txt`, `A-walk.txt` §5a |
| U6 | browser on :8710, light and dark: Serve on GR00T N1.5 shows the preflight before Start (no free chip, four holders with stop commands and Stop buttons, Serve disabled; a holder's Stop opens the Stop dialog, Escape closes only it); Models names each chip's holder; New here hidden (not a newcomer; ui's mock covers the newcomer box, seen in round 2); axe clean; no console error | **PASS** | `web-v3/` (30/30, shots) |
| U7 | the docs' read-only steps as written (first-steps.md: `list`, `spec`, `check`, `bench`; demo.md: `demo open`, `ui`, `home`, `home migrate --dry-run`) print what the docs show; every documented command exists (checked on main, same code) | **PASS** | `A-walk.txt` §7, `../r2/U7-walk.txt` |
| U8 | not re-run on the tag (lead and qa PASS on main; the tag adds the version and web/dist only) | PASS on main | `../r2/U8.txt` |

## Suites on the release (through the installed tt, :8710)

| Suite | Result |
|---|---|
| `tests/e2e/v3` (read-only) | **57 passed, 8 skipped** (owner-only 1, no free chip 3, QA_LOAD 2, no CPU server 2): `suite-v3/` |
| `tests/e2e/v3/test_685_sim.py` with a CPU reference policy server on :8769 (qa's, stopped after) | **3 passed**: `suite-v3-sim/` |
| `web/e2e/v3` (light + dark) | **30 passed**: `web-v3/results.json` |
| `web/e2e/v2` (qa config, light + dark) | **97 passed, 25 skipped** (mock-only gallery, opt-in QA_* runs, no failed step on this stack): `web-v2/results.json`, `web-v2.txt` |

## Findings

- **R2-F2 (nit, follow-up)**: `tt robotics demo run "" --preset quick` (an empty TARGET, as `demo run "$SKILL"` with an
  unset variable gives) prints a card "Method Not Allowed · POST /api/skills//run → 405" and exits 1. Expected: a usage
  error naming the missing skill id or video, exit 2, as for a missing argument. Seen by accident: qa's script passed an
  empty id (`U5-run.txt`).
- Not findings: `tt robotics list` and the catalog footer say `p300x2` for this p300c box (round 1, tt's catalog name);
  `demo status` lists the optional gr00t group as blocked by X-VLA on chip 3 (as documented).

## Verdict

**SHIP.** U1, U3-U7 PASS on v2.1.0b2 with the installed tt only; U2 and U8 PASS from main (unchanged by the tag). One
nit (R2-F2), a follow-up, no re-cut (D36).

```
VERIFICATION REPORT (release v2.1.0b2, 89faaab)
Build:     PASS  (installed by the team's tt; tt robotics --version 2.1.0b2 (89faaab); app :8710 2.1.0b2)
Tests:     PASS  (tests/e2e/v3 57 + 3 sim, 8 skipped with reasons; web/e2e/v3 30/30; web/e2e/v2 97, 25 skipped)
Security:  PASS  (no host name or box address in evidence/qa: text and binary grep 0; no traces kept)
Human:     PASS  (terminal walk U1-U7 as documented; browser light and dark, screenshots read)
Overall:   READY (SHIP), nit R2-F2 for a follow-up
```
