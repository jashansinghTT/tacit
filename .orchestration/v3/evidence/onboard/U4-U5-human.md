# onboard: human pass for U4 (first screen) and U5 (short verbs), slice 1

Branch `v3/onboard`: 72e192d (short verbs), 8c83914 (first screen, GET /first), da30c1b (the renderer writes
`demo ingest`), c8bb2d0 (keeps status's app command). `u4-human.txt` is the U4 run on c8bb2d0 (19:14:51Z, same
results as the first run, kept as `u4-human-560339a.txt`). The other runs name 560339a and 94a42d6: the same commits before their test file's SSH addresses were
replaced by documentation addresses (RFC 5737; the code is byte-identical, `git diff 560339a 8c83914` is that one
test file). Every run below is from a fresh `bash -l` through the team's tt (`tt robotics …`, the forwarder),
pointed at this branch with tt's own tool override `TT_TOOL_BIN_TT_ROBOTICS` (tt's variable, not TT-Robotics'). Times
are from `date -u` in the files. Nothing was served, started or stopped.

## U4: `tt robotics` with no arguments (`u4-human.sh`: 18:53:58Z on 560339a, 19:14:51Z on c8bb2d0)

No `TT_ROBOTICS_*` variable set (the script prints the count: 0). This shell came in over SSH
(`SSH_CONNECTION=<client-ip> 58956 <box-ip> 22`).

| Point (task step 1, D40) | Result |
|---|---|
| What runs on this box, one line per model group | **PASS**: `chip 0 vision HaMeR, Gaze-LLE, RF-DETR, VGGT-1B reference app`, `chip 1 speech …`, `chip 2 llm …`, `chip 3 xvla-base-p150 changh95/xvla-base-p150 policy`, then `Free chips: none · health and endpoints: tt robotics status` |
| The app's URL, or that it is not running with the command that starts it | **PASS** both ways: from the checkout's own home (a checkout's home is the checkout) `Not running. Start it: tt robotics ui`; with a home whose app answers (`u4-human-apphome.txt`, the release's demo home as a stand-in for core's one-home slice, the only run with a `TT_ROBOTICS_*` variable) `http://127.0.0.1:8711` |
| `ssh -L` line when `SSH_CONNECTION` is set, none otherwise | **PASS**: `From your laptop: ssh -L 8711:127.0.0.1:8711 jashan@<box-ip>, then open http://127.0.0.1:8711` (host and port from SSH_CONNECTION, user from the environment); the same run with `env -u SSH_CONNECTION` prints the URL only. Only shown for a running app (the port is known then) |
| Three commands to try, in stage order, from what runs | **PASS**: X-VLA serves → `tt robotics spec xvla-base-p150`, `check …`, `bench …`, each with why. The no-policy cases (`list`, `serve MODEL`, `demo up` or `demo ingest <sample>`) are on a box state I may not create (the chips are the lead's and core's): tests `test_nothing_running_and_no_app`, `test_with_no_policy_list_serve_then_the_reference_app` |
| Fast, no chip opened, no network | **PASS**: 0.49 s wall (`time`, three more runs 0.48-0.49 s). `strace -f` of the whole tree: the one `/dev/tenstorrent` access is tt-cli's `tt model ps --json --no-probe` listing the directory (`O_DIRECTORY`), the call `status` makes; strace of each part alone: the forwarder 0, `tt model ps` 1 (directory), `tt robotics status` (release code) 1 (directory). No chip node opened. No health probe, no catalog read (test `test_the_first_screen_opens_no_chip_and_probes_nothing`) |
| `--json` | **PASS**: one document, keys `app commands commit error free_chips newcomer running ssh try version` (CONTRACT 3 `/first`, D45); `tt robotics --json status` is a usage error naming `tt robotics status --json` (exit 2) |
| `--help` unchanged | **PASS**: `diff` of this branch's `tt robotics --help` against the installed release's: identical (and byte-identical to main's in both frontends before/after, checked at the start) |
| Run without tt | **PASS**: `tt-robotics` alone writes its commands `tt-robotics spec …` |
| `demo up` and `ui` end with the same URL lines | `demo open` **PASS** on the box (`ssh -L 8710:127.0.0.1:8710 jashan@<box-ip>, then open …`; nothing without SSH). `ui` and `demo up` on the box: NOT RUN yet: from a checkout today both would start a second app beside the one on :8710 (problem 1, core's), so they wait for core's app detection; tests `test_ui_ends_with_the_ssh_line`, `test_demo_up_ends_with_the_ssh_line_and_the_first_step` |
| GET /api/robotics/first | **PASS** on the real app object, this box (`first-api-real-box.txt`): 200 in 0.39 s, in OpenAPI, `tt robotics …` commands without the forwarder's variable |

## U5: the short verbs (`u5-human-release-app.sh` → `u5-human-release-app.txt`, 18:55:35-19:00:23Z)

A stand-in run on the release app (2.1.0b1 on :8711): `TT_ROBOTICS_HOME` names the release's demo home so the verbs
reach an app of the current version; today the default app on :8710 is the old 2.0.0b2 one in `~/.tacit` that core's
one-home slice replaces (D38), and core moves this home's skills to `~/.tt-robotics`. Lead OK at 18:55Z; ordinary
requests to the reference models on chips 0-2, one at a time; every model answered. The no-variable rerun follows core's
slice on main.

| Point (task step 2, D41) | Result |
|---|---|
| `demo ingest VIDEO [--title --expert --consent]` = `demo skill ingest` | **PASS**: `tt robotics demo ingest …/vase.mp4 --title "QA onboard: vase (demo ingest)" --expert "Onboard QA" --consent` → `Skill sk_806fc782 is ready` (59 s, 3D check verified 0.90). `demo --help` lists `ingest` before `run` under "Skills and lessons"; its `--help` is `skill ingest`'s apart from the usage line. No top-level `tt robotics ingest` (D41: inside `demo`) |
| `demo run SKILL` works (the whole pipeline; argument unchanged: a skill id or a video) | **PASS**: the Next line pasted as printed, `tt robotics demo run sk_806fc782 --preset quick` → task check, dataset ds_aead7244, training tr_5112c0eb, evaluation `test-id 50 38 (76%) 62.6-85.7`, 1 min 32 s, exit 0 |
| Every "Next:" line on the reference app's path names the short form | **PASS**: after a ready skill `Next: tt robotics demo run sk_… --preset quick` (+ one note: what it runs, realistic takes 10-15 min), from both `demo ingest` and `demo skill ingest`; `demo up` ends `Next: tt robotics demo ingest <sample>` (test; on the box after core's slice); the empty skill list `No skills yet. Make one: tt robotics demo ingest VIDEO` (test); `demo run`'s own last line (export · deploy) is unchanged, those verbs have no longer form. The web UI's New skill preview now reads `tt robotics demo ingest …` (renderer, da30c1b; mock studio spec 8/8) |
| The long forms still work | **PASS**: `tt robotics demo skill ingest …/jars.mp4 --title "QA onboard: jars (skill ingest)"` → `sk_1638bd38` ready (2 min 15 s, 6 steps, verified 0.95); `demo task init --help` and the other step verbs unchanged (tests: test_skill_ingest_uploads_processes_and_follows_the_job, test_run_all's `run` alias tests) |

The skills are titled `QA …`, which the app's default lists leave out.

## Still to do on the box (after core's one-home slice is on main)

- U4/U5 again from a plain `bash -l` with no `TT_ROBOTICS_*` variable at all: the first screen naming the app core's
  detection finds on :8710, `demo ingest`/`demo run` against it.
- `tt robotics ui` and `tt robotics demo up` ending with the address line and Next, on the box (from a checkout today
  both would start a second app, problem 1).
- D44: the first screen names `tt robotics home` only when an old home exists (core's verb is not on main yet).

Note for publishing: `u4-human*.txt` and this file show this box's and the SSH client's internal
addresses (that is the point of the ssh line); the code and tests use documentation addresses only.
