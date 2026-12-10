# DEVSTACK-677 — core slice 3: `tt robotics status`, `stop NAME`, `logs NAME` (+ GET /status, POST /stop, GET /logs)

Branch `v3/core` at **2fed08b** (one commit on main 617c7f1). Human pass `677-human.sh` from a fresh `bash -l`; the
file `677-human.txt` is the run at 19:14:12Z on 2fed08b. An earlier run at 19:01:34Z (code before the docker-logs tail
and the wording of `why`; its file was overwritten by the re-run) is quoted below where it shows what the box had then:
a policy and the perception stack serving together. Nothing was stopped in any run; one ordinary TTS request was sent
to the reference stack's S2 Pro to watch `busy`.

## Definition of done

| # | Point | Result |
|---|---|---|
| 677.1 | With a policy and a perception stack running, one row per model incl. each co-host member, right chips and endpoints | **PASS**: 19:01:36Z, X-VLA (policy's, chip 3) and the reference stack (vision co-host chip 0, speech co-host chip 1, gpt-oss chip 2): 9 rows, each co-host member its own row; chips match docker's device list and endpoints its published ports (same run: `docker ps` + `docker inspect` devices). Table below. |
| 677.2 | `--json` gives the same data in a stable shape | **PASS**: `{models, app, free_chips, command}`, each row `{name, model, role, group, chips, endpoint, health, why, uptime_s, container, stack, started_by, commands}`; test `test_status_json_is_stable` pins it on a recorded box (fixtures/running/, recorded 18:56Z). GET /api/robotics/status returns the same (test + the pass). |
| 677.3 | `stop --stack FILE` stops everything the stack started and nothing else | step 6 (stacks). `stop NAME` built: `tt model stop` for the container; a co-host member alone is refused (exit 2, "stop all of them: tt robotics stop speech"); unknown name exit 1. No real stop in this pass (tests cover the argv). |
| 677.4 | A model in a long request shows as busy | **PASS**: 19:14:34-19:14:51Z S2 Pro `busy — running a request on the chip` (the co-host's `device_owner`) during a 25.5 s TTS request; 19:14:57Z back to `ready`; Whisper in the same co-host stayed `ready` throughout. Also seen live at 19:01:36Z: VGGT busy under someone else's request. The D4 rule (a time-out within 120 s of an answer is busy) is tested (`test_a_timed_out_check_is_busy_after_a_recent_answer_and_down_after_the_grace`). |
| 677.5 | Tests cover a co-host container fixture with several published ports | **PASS**: `test_one_row_per_model_with_each_co_host_member…` (vision 21000-21004, speech 21010-21013, recorded), `test_a_co_host_outside_the_recipe_is_read_from_its_status_endpoint`. 21 tests in `test_robotics_status.py`. |
| 677.UI | Running models on the Models page | ui's; GET /status, POST /stop (409/404/400 shown live), GET /logs/{name} answer. |

`status` at 19:01:36Z (first run; 1.57 s):

```
NAME            MODEL                                     ROLE        CHIPS  HEALTH  ENDPOINT                   UPTIME   GROUP
hamer           HaMeR                                     perception  0      ready   http://127.0.0.1:21000     16h 39m  vision (reference)
gaze            Gaze-LLE                                  perception  0      ready   http://127.0.0.1:21001     16h 39m  vision (reference)
rfdetr          RF-DETR                                   perception  0      ready   http://127.0.0.1:21002     16h 39m  vision (reference)
vggt            VGGT-1B                                   perception  0      busy    http://127.0.0.1:21003     16h 39m  vision (reference)
whisper         Whisper large-v3                          perception  1      ready   http://127.0.0.1:21010     17h 12m  speech (reference)
s2pro           S2 Pro                                    -           1      ready   http://127.0.0.1:21011     17h 12m  speech (reference)
music3          MiniMax Music 3                           -           1      ready   http://127.0.0.1:21012     17h 12m  speech (reference)
llm             jashansinghTT/gpt-oss-20b-blackhole-fast  -           2      ready   http://127.0.0.1:21020/v1  17h 12m  (reference)
xvla-base-p150  changh95/xvla-base-p150                   policy      3      ready   http://127.0.0.1:21030     4m 16s   -
   vggt: busy, running a request on the chip
   Reference app: running at http://127.0.0.1:8711
   Free chips: none
```

What the box did afterwards, and status said so (19:06Z on): the vision co-host stopped answering on every port, its
status port included, from 19:02:40Z (its log ends there after a burst of concurrent `/predict` from three apps: :18714
not ours, our :8710, another session's uvicorn; its one process at 100% CPU). `status` shows the four members `down —
not answering (no answer in 2 s: a long request, or hung)`; X-VLA left chip 3 at about 19:07Z (policy's), so `status`
lists it no more and says `Free chips: 3`. Reported to the lead at 19:08Z; nothing touched.

Found and fixed in the pass: tt's bundle logs take no `--tail` (exit 2, "use docker logs --tail"), so `logs --tail`
and `--json` read the container's tail with `docker logs`, as tt advises; without `--tail` it is `tt model logs`.

## Suites (worktree venv, separate calls) — `suites-2fed08b.txt`

| | main 617c7f1 (slice 2) | HEAD 2fed08b |
|---|---|---|
| backend/tests | 288 passed, 1 skipped | **308 passed, 1 skipped** |
| tests/contract | 91 passed | **91 passed** |

## VERIFICATION REPORT (ECC verification-loop)

```
Build:     PASS  (imports; `status` 1.6 s on this box with 9 rows probed in parallel)
Types:     NOT PERFORMED (no Python type checker configured here)
Lint:      PASS for new code (ruff findings in the new files fixed; the rest pre-existing or first-party import order)
Tests:     PASS  backend 308/1 skipped (+20), contract 91
Security:  PASS  argv lists only (no shell); names from the API are resolved against running rows before any command
           is built; health probes are HTTP GETs with 2 s timeouts to 127.0.0.1; nothing opens a chip (v3 D17)
Diff:      9 files (+ 4 recorded fixtures), all in core's scope

Overall:   READY for review
Target:    VERIFIED on this box: 677.1 (19:01:36Z), 677.2, 677.4 (19:14Z); stop refusals, logs, API
Next permitted step: step 5-6 (demo on stacks/reference.yaml, serve/stop --stack → 677.3, 674)
```
