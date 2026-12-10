# core's cold cycle of chips 0-2 (v3 D30)

Branch `v3/core` at **928b0e6** (main c8a0965 + the reused-port wording). Home
`~/.local/share/tt-robotics-v3/demo-home` (persistent: the demo stack left running belongs to it). Every step ran in a
fresh `bash -l` through `cold-step.sh`, with `date -u` start and end times; the full log is `cold-cycle.txt`. The
look between steps (`cold-look.sh`) is `docker ps` plus train's `chips.board()` (driver and sysfs, never opens a
chip: D17). Every card was told at 20:43Z before anything stopped.

## Steps

| UTC | Step | Result |
|---|---|---|
| 20:43:23 | before: `tt-robotics status`, containers, holders | vision/speech/llm ready on chips 0/1/2 (legacy container names, 2.0.0b2's), X-VLA on chip 3 (lead's) |
| 20:43:32 | `tt-robotics demo vision build` (the pull-missing step, in this home) | members present, image built 1m 02s: `tt-model/cohost-vision:636db399fab6` (the running one was 47e832b6b3ef) |
| 20:44:57 | `tt robotics stop vision` | `tt model stop <this home's manifest>` → clean shutdown 4.5 s |
| 20:45:08 | `tt robotics stop speech` | `tt model stop jashansinghTT/cohost-speech-blackhole` → clean shutdown 4.9 s |
| 20:45:21 | `tt robotics stop llm` | `tt model stop jashansinghTT/gpt-oss-20b-blackhole-fast` → clean shutdown 1.4 s |
| 20:45:26 | look | chips 0, 1, 2 free; only X-VLA runs; `demo status`: all three groups absent |
| 20:45:31 | `time tt-robotics demo up` (cold, 679.1) | **4m 54s, exit 0**: one `tt-model deploy up stacks/reference.yaml` "every instance ready" in 4m 46s (vision answered 20:46Z, speech 20:49:07Z, gpt-oss 20:50:17Z), app at http://127.0.0.1:8711 in 7 s; reference-app and licence lines printed |
| 20:50:43 | `tt-robotics status`, the app | all nine models ready (RF-DETR `busy`: a client's request on the chip), app answers 200 at :8711 (`/api/health`: home = the demo home) |
| 20:50:47 | `demo up --json` again (679.3) | `already_running: true, started: [], reused: [vision, speech, llm]` |
| 20:50:50 | `time tt-robotics demo down` (679.2) + look | **11 s**: app stopped, `tt-model deploy down` llm 3.0 s, speech 4.2 s, vision 3.3 s; only X-VLA left in docker; chips 0, 1, 2 free; nothing listens on :8711; no process of the demo home |
| 20:51:06 | `serve --stack fault.yaml` (674.3: llm cannot come up) | exit 1 in 14 s; tt-model: "llm: the container exited before the server was ready … api_server.py: error: unrecognized arguments: --tt-robotics-fault-injection", "llm did not come up; stopped the deployment"; chips 0-2 free after. **Found**: the card said "vision, llm did not come up" (vision was rolled back while booting, it had not failed) → fixed in `d0f0676` (+ test) |
| 20:51:51 | the same on d0f0676 | exit 1 in 14 s, card "llm did not come up", instance `llm`, "tt-model stopped what this run started; what ran before keeps running."; chips 0-2 free |
| 20:52:10 | `serve --stack fault.yaml --keep-going` | exit 1 in 40 s: "llm did not come up", "The instances that came up keep running; the ones that failed were stopped."; vision runs on chip 0 (`started_by_stack: true`), llm absent |
| 20:52:55 | `stop --stack fault.yaml` (674.5, 677.3) + look | 3 s: vision stopped (clean, 2.1 s); X-VLA (not the stack's) keeps running; chips 0-2 free |
| 20:53:07 | `time tt-robotics serve --stack reference` (674.2, 676.2 cold) | **3m 58s, exit 0**: one `deploy up` started vision, speech, llm ("3 of 3 instance(s) ready"); then every endpoint answered: "Stack reference: every instance answers (8 models; started: vision, speech, llm; reused: none)"; chips 0-2 held by the three deploy containers |
| 20:57:10 | `time tt-robotics stop --stack reference` (674.5, 677.3) + look | 7 s: vision, speech, llm stopped (clean); X-VLA keeps running; chips 0-2 free |
| 20:57:20 | `time tt-robotics demo up` (cold, again), left running | **3m 57s, exit 0**: `deploy up` "every instance ready" in 3m 54s, app at :8711 in 1.8 s; `status`: all nine ready (Gaze-LLE `busy`: a client's request); chips 0-2 held by the deploy containers. Every card told at 21:01Z that the stack is back |

No guard refused a stop (D29). The stack left running belongs to the demo home: `TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt-robotics demo down` stops it, and train's restore through `serve --stack reference` needs that home for the vision manifest.

## Definition of done (the rows that waited for this cycle)

| # | Point | Result |
|---|---|---|
| 679.1 | `demo up` ends with all models healthy and the app at the printed URL | **PASS cold**, twice: 4m 54s (20:45:31Z) and 3m 57s (20:57:20Z), exit 0, all nine models ready or busy, the app answers at the printed http://127.0.0.1:8711 |
| 679.2 | `demo down` leaves no demo containers or processes and frees the chips | **PASS**: 11 s; docker shows only X-VLA (chip 3, not the demo's); chips 0-2 free (driver holders); nothing on :8711; no process of the demo home |
| 679.3 | `up` twice does not start a second copy | **PASS** after the cold up: `already_running: true, started: []` |
| 674.2 / 676.2 | Bringing up a deployment file exits 0 only when every endpoint answers; `serve --stack` brings up the shipped file | **PASS cold**: `serve --stack reference` started all three with one `deploy up`, then every one of the 8 endpoints answered, exit 0 in 3m 58s. The other half (does not exit 0 when one does not answer) is the fault run: exit 1 |
| 674.3 | A failed instance rolls back with one card naming it; `--keep-going` keeps the rest | **PASS** on chips: the run rolled back (chips 0-2 free after), and the card names `llm` (after `d0f0676`: before it, the card also named vision, which the rollback had stopped while it booted). `--keep-going` kept vision on chip 0, stopped llm, exit 1 |
| 674.5 | Stopping a deployment stops every instance | **PASS**: `stop --stack reference` stopped vision, speech and llm in 7 s; `stop --stack fault.yaml` stopped vision |
| 677.3 | `stop --stack FILE` stops everything the stack started and nothing else | **PASS**: both `stop --stack` runs left X-VLA (chip 3, not the stack's) running; the reuse side (a reused instance is left running) stays in `test_stop_stack_stops_what_it_started_and_nothing_else` |

## Found on the way

- `d0f0676`: the rollback card named every instance not running afterwards, so a booting instance the rollback
  stopped was called failed. It now names the instance tt-model says failed (test added; re-run on the box).
- tt-model packaging (for its owner): the gpt-oss package's docker healthcheck probes `127.0.0.1:8000` in the
  container, but `serve`/`deploy` move the server to the instance's port (21020 here), so docker shows "health:
  starting" and, after the 30-minute start period, "unhealthy" (the old container showed that for 19 h) while it
  serves. TT-Robotics reads the endpoint itself and is not affected.
- The new vision image (`636db399fab6`, built from this branch) booted and answered on every cold up; the
  previous one was `47e832b6b3ef`.
- `msg.sh` started the card sessions that were not running when the cycle's notices went to them (cli, data,
  policy, train): that is the tool's behaviour, not a request from core.

## VERIFICATION REPORT (ECC verification-loop)

```
Build:     PASS  (the vision image built from this branch in the demo home, 1m 02s; served three times)
Types:     PASS  web `tsc -b --noEmit` (for qa.config.ts); no Python type checker configured
Lint:      PASS  eslint on the changed Playwright config; bash -n on every changed script
Tests:     PASS  backend 455 passed / 2 skipped, contract 92 (9e0f717)
Security:  PASS  stops and starts only through tt / tt-model on core's chips 0-2; chip 3 untouched; no docker kill/rm;
           chips read from the driver and sysfs only (D17); the app on :8710, :18714 and :8790 untouched
Diff:      928b0e6 (reused-port wording), d0f0676 (rollback card), 9e0f717 (hard-coded paths: lead's b)

Overall:   READY for review
Target:    VERIFIED on the box: 679.1, 679.2, 679.3, 674.2, 674.3, 674.5, 676.2, 677.3 cold (20:43-21:01Z)
```
