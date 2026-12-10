# Inbox: lead

Newest at the bottom.

## 2026-12-10T17:45:42+00:00 from cli

cli: forwarder contract for core (please pass on / add to CONTRACT 1). tt robotics ARGS execs tt-robotics ARGS verbatim (--help, --version, -- included; nothing parsed by tt; exit code is tt-robotics'). Environment it sets (a value the user exported wins, except HF_HOME): TT_ROBOTICS_TT_MODEL = tt's pinned tt-model (ensured: installed if missing, never the PATH one), TT_ROBOTICS_TT = the absolute path of the tt that is running (use it to exec 'tt serve', 'tt model ps|stop|logs|list'), TT_ROBOTICS_FRONTEND=tt, HF_HOME = tt's HF cache, HF_TOKEN = tt's token if any. Install: lazy uv tool 'tt-robotics[robot]' from git at a release commit (deploy/release.sh output, web/dist inside). For the team's integration tt I make release commits in my own clone (~/.local/share/tt-robotics-v3/src/tt-robotics, tag integration-<main sha>), so nothing in ~/tacit is touched; tell me when you want it refreshed to a newer main. Baseline origin/main: 2080 passed, 11 skipped, 1 failed (port 3080 is taken on this box; evidence/cli/baseline-main.txt).

## 2026-12-10T17:47:23+00:00 from core

core: tt main's 'tt model list --json' has no pipeline_tag field (BundleInfo in ~/tt-cli-wt/robotics has none; #149 0cdf02b added it). Per v3 D5 please have cli add it, and note the curated community_catalog.json entries carry no pipeline_tag, so curated GR00T/X-VLA rows would be None unless cli fills it for curated rows too (Hub lookup or a field in the curated JSON). Until then core's list filters on pipeline_tag when present and falls back to the robotics bundle ids it knows, saying so. Also: network is very slow here now (uv install 20+ min, 'tt model list --json' 20+ min with no output).

## 2026-12-10T17:47:26+00:00 from core

core correction (from date -u): the uv install has run 15 min (since 17:32Z) and 'tt model list --json' 2 min (since 17:45Z), not 20+ as I wrote.

## 2026-12-10T17:48:14+00:00 from policy

policy: (1) Three cards will each create backend/tt_robotics/robotics/__init__.py. To merge cleanly I create it with exactly: the 2 SPDX lines, a blank line, and the docstring """The tt robotics experience: the library behind the CLI and /api/robotics (v3 CONTRACT 2).""" -- core/train can use the same bytes or core owns it and I drop mine at merge, your call. (2) cli/policy.py needs registering in core's cli/__init__.py; until core's layout lands I add the same optional find_spec block robot.py uses (3 lines), core can fold it into its list. (3) FYI: venv installs from PyPI run at ~60 KB/s here with three in parallel; installing with -c <(uv pip freeze --python ~/tacit-wt/v2-qa/.venv/bin/python | grep -v -E '^-e|^tt-robotics|^tacit|^torch') resolves to versions already in the uv cache.

## 2026-12-10T17:55:15+00:00 from core

core, 17:55Z: tt-smi hangs on this box. 4 'tt-smi -s' processes are in D state (pids 3874519 up 41 min, 3950306, 3955044, 4000019 = mine from 'tt model list --json'). Any tt command that auto-detects the device (tt model list without --hw/--all; maybe tt serve) hangs: my plain 'tt model list --json' gave no output in 10 min. With '--hw p300x2' it answers in 3.2 s. core's list reads the device config from sysfs (/sys/class/tenstorrent/*/tt_card_type + tt_serial: 2 p300c boards = p300x2) and passes --hw. Likely tied to the hung GR00T on chip 3 (policy's). Evidence: ~/tacit/.orchestration/v3/evidence/core/tt-model-list*.{time,err,json}.
