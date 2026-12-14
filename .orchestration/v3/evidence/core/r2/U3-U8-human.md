# core, round 2, slices 2-3: the serve preflight (U3; v3 D39, D42, D43) and a clean tree (U8)

Branch `v3/core` at **fd67d98** = 47825b0 (slice 1, `U1-U2-human.md`) + `9bdb2bd` (the preflight) + `06ada53` (contract
fixtures compared, not rewritten) + `fd67d98` (the preflight card says "Nothing was started" once; two unused test
imports). Human pass on this box, 2026-12-14, from a plain `bash -l` (team's tt on PATH, 0 `TT_ROBOTICS_*`/`TACIT_*`
variables; `step.sh` prints the count). `$WT` = v3/core's `tt-robotics`: the team's tt still forwards to the release
2.1.0b1, which has no preflight. Log: `chip3.txt` (taken at 9bdb2bd; fd67d98 only drops the repeated sentence from the
card's detail). Chip 3 is core's (D42); the lead stayed off the real API from 19:15Z until X-VLA answered.

## What happened (UTC)

| Time | Step | Result |
|---|---|---|
| 19:21:00 | look | four model containers up; X-VLA `/health` 200 on 20000 |
| 19:21:00 | `$WT serve changh95/xvla-base-p150 --device-id 3` | exit 1 before tt ran: "Chip 3 is held by xvla-base-p150", "Nothing was started.", "Free chip 3: tt robotics stop xvla-base-p150", "Or let serve pick a free chip: tt robotics serve changh95/xvla-base-p150" |
| 19:21:01 | `$WT serve changh95/xvla-base-p150` (nothing asked) | exit 1: "No free chip for changh95/xvla-base-p150", chips 0-3 each named (vision, speech, llm, xvla-base-p150) with "Free chip N: tt robotics stop …" and "See what runs: tt robotics status" |
| 19:21:02 | `… --port 20000 --device-id 3 --dry-run --json` | the same card; JSON `ok: false`, `preflight.reason: chip_taken`, holder `(3, xvla-base-p150, tt robotics stop xvla-base-p150)` |
| 19:21:15 | scratch app (`demo serve --port 18731`, scratch home; stopped after) GET `/api/robotics/serve/preflight` | `chips=3`: `chip_taken` with the stop command; no chips: `no_free_chip`, 4 holders |
| 19:21:15 | POST `/serve` X-VLA onto chip 3 | 409 `already_running` (the check before the preflight: X-VLA itself serves) |
| 19:21:33 | POST `/serve` GR00T N1.6 onto chip 3, and with no chip | 409 `preflight` "Chip 3 is held by xvla-base-p150" (`detail.reason` chip_taken) and 409 `preflight` "No free chip for changh95/GR00T-N1.6-3B-p150" (no_free_chip); no job in the scratch app; four containers still up |
| 19:21:51 | `tt robotics stop xvla-base-p150` (the release) | `tt model stop changh95/xvla-base-p150`: clean shutdown 2.8 s |
| 19:21:55 | `$WT serve changh95/xvla-base-p150 --yes` | "✓ preflight  tt serves it on chip 3, port 20000 (picked: the first free chip and port)", then "Running: tt serve changh95/xvla-base-p150 --yes" (exactly what was typed, 676.5), tt's checklist and ready card: endpoint http://127.0.0.1:20000, "Ready in 22.3s"; next steps (status, logs, spec, check, bench, stop). `--yes` only because tt asks before an unverified bundle and this shell has no terminal |
| 19:22:28 | look | `tt robotics status`: xvla-base-p150 chip 3 ready, uptime 31 s; 20000/21000/21010/21020 `/health` 200; `$WT serve … --dry-run` refused again ("No free chip"): the box is full. X-VLA left serving |
| 19:23:59-19:26:37 | U8: `git status --porcelain` before and after both suites (`u8-suites.txt`) | unchanged (only the edits not yet committed then, which are 06ada53 and fd67d98); nothing new under the repository root. backend 621 passed / 1 skipped, contract 98, on the tree committed as fd67d98 |

## Definition of done

| # | Point | Result |
|---|---|---|
| U3 | `serve MODEL` onto a taken chip or port refuses before anything starts, naming the holder and the freeing command; with nothing requested it picks a free chip and port and says so; `--dry-run` and `POST /serve` say the same | **PASS** on chip 3: the refusal while X-VLA held it (CLI, `--dry-run --json`, GET preflight, POST 409 `preflight` before any job), then the pick (chip 3, port 20000) and a real serve to ready. Port refusal, a holder outside docker (its pick passed on as `--device-id`), a two-chip whole board, a co-host's run of ports, a chip that does not exist, a job's result carrying `preflight`: `test_serve_preflight.py`, `test_robotics_serve.py` |
| U8 | Contract tests leave the tree clean; a checkout run leaves no `cache/` in the repository | **PASS** for the tests (`u8-suites.txt`; `test_a_fixture_that_differs_fails_and_is_left_as_it_was`). `cache/`: nothing writes `<checkout>/cache` since 154a767 (the catalog copy is under `run/cache`, ignored). The stray `~/tacit/cache/` (one `tt model list` copy from 2026-12-10 18:48, untracked) is still there: my `rm` was refused by the session's permission guard, so the lead or the user removes it |

## VERIFICATION REPORT (ECC verification-loop)

```
Build:     PASS  (Python, nothing to build; every changed module imports)
Types:     n/a   no Python type checker configured; web untouched (ui builds the dialog on CONTRACT 3)
Lint:      PASS  ruff F/E9 on every Python file changed since 522e241: clean except test_robotics_serve.py:127's F541,
           which predates this round
Tests:     PASS  fd67d98's tree: backend 621 passed / 1 skipped, contract 98; the tree is the same after the suites
Security:  PASS  the preflight reads only what never opens a chip (driver listing, docker, connect to 127.0.0.1 ports,
           /proc/net/tcp and this user's /proc fds); chip 3 only (core's, D42), stopped and served through tt; chips
           0-2 untouched; the scratch app ran on :18731 from a scratch home and was stopped; tests read a fake box
           (in-process FreeBox; a serve job's CLI reads one through TT_ROBOTICS_PREFLIGHT_BOX)
Diff:      9bdb2bd (preflight: serving.preflight, CLI, POST /serve 409, GET /serve/preflight), 06ada53 (fixtures),
           fd67d98 (wording, imports)

Overall:   READY for review
Target:    VERIFIED on the box: U3 on chip 3 (refusals, then X-VLA served again through the preflight, left serving);
           U8 by git status around the suites (except the stray ~/tacit/cache/, which needs the lead or the user)
```
