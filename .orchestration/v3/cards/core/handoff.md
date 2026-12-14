# Handoff: core, round 2 (one home U1/U2, serve preflight U3, clean tree U8; v3 D38, D39, D42-D44)

Merge **`v3/core` fd67d98** (= main 522e241 + the five commits below; one review for steps 1-3 as the lead asked at
19:15:28Z, with U8).

| commit | what |
|---|---|
| `9ff6f1c` | One home: `~/.tt-robotics` (or `TT_ROBOTICS_HOME`) is the only default; an old `~/.tacit` is not read, and state-reading commands say once a day that `home migrate` moves it in. `home` and `home migrate [--from DIR] [--dry-run] [--json]` (refused while anything runs from the source; copies what the home lacks, never overwriting; merges the old DB's rows; renames ~/.tacit to `~/.tacit-backup-<time>`; `--from` leaves DIR). `status`, `demo status`, `ui`, `demo up` find a TT-Robotics app of another home on 8710-8729, name its version and home, never start a second; `ui --replace` stops only such an app process. Status JSON keys (CONTRACT 1 and the status document). Doc lines per D44; LIFECYCLE.md |
| `47825b0` | `home migrate` refuses in a checkout unless `TT_ROBOTICS_HOME` names the target |
| `9bdb2bd` | The serve preflight: chip(s) and port resolved and checked before tt runs; a taken one refused with the holder and the freeing command; nothing asked: the first free chip(s) and ports picked as tt-model picks them and said, tt serve gets exactly what was typed (`--device-id` added only when a process outside docker holds tt-model's own pick); no free chip: every holder with its stop command. In `--dry-run`, `--json`, a job's result, POST `/serve` 409 `preflight`, GET `/serve/preflight` (CONTRACT 3, relayed to ui). `--device-id` takes `0,1` |
| `06ada53` | Contract fixtures compared with what the commands print (versions aside), rewritten only with `TT_ROBOTICS_WRITE_FIXTURES=1` (U8) |
| `fd67d98` | The preflight card says "Nothing was started" once; two unused test imports |

## How to check it

```bash
cd ~/tacit-wt/v3-core && git checkout --detach fd67d98
.venv/bin/python -m pytest backend/tests -q     # 621 passed, 1 skipped
.venv/bin/python -m pytest tests/contract -q    # 98 passed
git status --porcelain                          # unchanged by the suites
bash -lc 'tt robotics status; tt robotics demo status'               # no variable: the release app on :8710, ~/.tt-robotics
bash -lc '~/tacit-wt/v3-core/.venv/bin/tt-robotics serve changh95/xvla-base-p150 --dry-run'   # box full: "No free chip", four holders
git checkout v3/core
```

Evidence (`evidence/core/r2/`): `U1-U2-human.md` (the box move, the guards I missed, the slip and its undo, DoD,
verification report), `U3-U8-human.md` (the chip-3 pass and U8, DoD, verification report), `box-move.txt`,
`counts-and-health.txt`, `u1-checks.txt`, `chip3.txt`, `u8-suites.txt`, `suites-47825b0.txt`. CONTRACT 1 and the status
document edited in `~/tacit/.orchestration/v3/CONTRACT.md` (uncommitted, yours); CONTRACT 3's preflight row is yours
from my message.

## On this box now

The release app (2.1.0b1) on :8710 from `~/.tt-robotics` (pid 941394); :8711 free; `~/.tacit-backup-20261214T190420Z`
and the demo home kept as backups; the demo stack on chips 0-2 untouched; X-VLA on chip 3 served again through the
preflight at 19:22:19Z and left serving (port 20000).

## Open

- The stray `~/tacit/cache/`: removed by the lead (19:32Z); nothing writes `<checkout>/cache` since 154a767.
- The team's tt still forwards to the release 2.1.0b1: `tt robotics home`, `ui --replace` and the preflight reach a
  plain shell with v2.1.0b2 (the cli card's pin bump, D37).

## Reopen (lead 19:48Z): two fixes before v2.1.0b2, `v3/core` 65b2e2d9 (on main aec245f5)

| commit | what |
|---|---|
| `b671a027` | qa 19:45Z: a taken requested chip is refused with the requested port checked too: both holders named with their stop commands ("chip 3 and port 20000" once when one container holds both), cause "Chip 0 is held by vision, port 20000 by xvla-base-p150", and the "let serve pick" command drops a taken port (keeps a free one) |
| `65b2e2d9` | onboard's nit: "1 step" for a one-step skill (`cli/verbs.py` `_skill_ready`), with a test |

Suites on the committed tree: backend 653 passed / 1 skipped, contract 99, `git status` unchanged by them; ruff clean on
the changed files. Dry runs on the box (`evidence/core/r2/qa-followup.txt`, 19:54Z): qa's `--device-id 0 --port 20000`
names vision (chip 0) and xvla-base-p150 (chip 3 and port 20000) and suggests `tt robotics serve
changh95/xvla-base-p150`; `--device-id 3 --port 20000` names X-VLA once; a free `--port 20005` is kept; nothing started,
X-VLA still answers.
