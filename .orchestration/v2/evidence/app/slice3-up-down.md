# Slice 3 on the real box: tacit status, up, down (reuse only, DECISIONS 20)

2026-11-30T17:53:10Z. v2/app at b0e07c4, scratch TACIT_HOME=~/.cache/tacit-v2-app/up-home (so the recipe's vision manifest path differs from the one the running vision group was served from: it must still be recognised, by container name). Models were served by the cli card through tt and are owned by the lead; nothing here served, stopped or restarted a model.

## Containers before
```
tt-model-cohost-speech-blackhole-p150  Up 38 minutes
tt-model-cohost-vision-p150  Up 32 minutes
tt-model-gpt-oss-20b-blackhole-fast-p150  Up 38 minutes (unhealthy)
tt-model-gr00t-n1.7-3b-p150-default  Up 37 minutes
```

## Commands
```
$ tacit status
 tacit      2.0.0b1 (b0e07c4)
 home       ~/.cache/tacit-v2-app/up-home
 app        not running
 recipe     default · 8 of 9 models answering
 chip 0     vision   HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          ready  (not started by tacit)
 chip 1     speech   Whisper large-v3, S2 Pro, MiniMax Music 3  ready  (not started by tacit)
 chip 2     llm      gpt-oss-20b                                ready  (not started by tacit)
 chip 3     gr00t    GR00T N1.7                                 booting  (not started by tacit)
 licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
(exit 0)

$ tacit status --json   (summarised: ready, app, and per group name/state/chips/started_by_tacit; stdout is JSON only)
{"ready": false, "app": {"running": false, "pid": null, "url": null, "healthy": false}, "groups": [["vision", "ready", [0], false], ["speech", "ready", [1], false], ["llm", "ready", [2], false], ["gr00t", "booting", [3], false]]}
(exit 0)

$ tacit up --wait 5 --port 18713
 ✓ recipe default · 4 groups  vision ready, speech ready, llm ready, gr00t booting
 ○ vision  chip 0  already running, reused
 ○ speech  chip 1  already running, reused
 ○ llm     chip 2  already running, reused
 ○ gr00t   chip 3  already running, reused  (still booting)
 ✗ gr00t   chip 3  not ready after 5.0s
╭─ ✗ gr00t did not come up ────────────────────────────────────────────────────╮
│                                                                              │
│  Left running (it was running before): gr00t. Ready groups stay up; the app  │
│  was not started.                                                            │
│  → See the model: tt model logs changh95/GR00T-N1.7-3B-p150                  │
│  → Try again: tacit up                                                       │
│                                                                              │
╰──────────────────────────────────────────────────────────────────────────────╯
(exit 1)

$ tacit up --recipe /home/jashan/.cache/tacit-v2-app/up-home/no-gr00t.toml --port 18713
 ✓ recipe no-gr00t · 3 groups  vision ready, speech ready, llm ready
 ○ vision  chip 0  already running, reused
 ○ speech  chip 1  already running, reused
 ○ llm     chip 2  already running, reused
 ✓ app  http://127.0.0.1:18713  1.0s
Tacit is running: http://127.0.0.1:18713
(exit 0)

$ tacit status
 tacit      2.0.0b1 (b0e07c4)
 home       ~/.cache/tacit-v2-app/up-home
 app        running at http://127.0.0.1:18713 (pid 2417159)
 recipe     no-gr00t · 8 of 8 models answering
 chip 0     vision   HaMeR, Gaze-LLE, RF-DETR, VGGT-1B          ready  (not started by tacit)
 chip 1     speech   Whisper large-v3, S2 Pro, MiniMax Music 3  ready  (not started by tacit)
 chip 2     llm      gpt-oss-20b                                ready  (not started by tacit)
 licences   HaMeR/MANO and VGGT: non-commercial · S2 Pro: Fish Audio Research Licence
(exit 0)

$ tacit up --recipe /home/jashan/.cache/tacit-v2-app/up-home/no-gr00t.toml --port 18713
 ✓ recipe no-gr00t · 3 groups  vision ready, speech ready, llm ready
Tacit is already running: http://127.0.0.1:18713
(exit 0)

$ curl /api/health
{"ok":true,"version":"2.0.0b1","home":"/home/jashan/.cache/tacit-v2-app/up-home","recipe":"no-gr00t","pid":2417159}

$ cat $TACIT_HOME/run/state.json
{"recipe": "no-gr00t", "recipe_path": "/home/jashan/.cache/tacit-v2-app/up-home/no-gr00t.toml", "groups": {"vision": {"container": "tt-model-cohost-vision-p150", "started_by_tacit": false}, "speech": {"container": "tt-model-cohost-speech-blackhole-p150", "started_by_tacit": false}, "llm": {"container": "tt-model-gpt-oss-20b-blackhole-fast-p150", "started_by_tacit": false}}, "app": {"started_by_tacit": true, "pid": 2417159, "port": 18713, "url": "http://127.0.0.1:18713"}}

$ tacit down
 ✓ app  stopped
 ○ llm     left running (it was running before tacit up)
 ○ speech  left running (it was running before tacit up)
 ○ vision  left running (it was running before tacit up)
(exit 0)

$ tacit down
Nothing to stop.
(exit 0)

```

## Containers after
```
tt-model-cohost-speech-blackhole-p150  Up 38 minutes
tt-model-cohost-vision-p150  Up 32 minutes
tt-model-gpt-oss-20b-blackhole-fast-p150  Up 38 minutes (unhealthy)
tt-model-gr00t-n1.7-3b-p150-default  Up 38 minutes
```
Same four containers before and after; the app on :18713 is gone (000 = no answer).

The first `up` (default recipe) failed because of the box's real state: GR00T on chip 3 has been booting since 17:16 and never answered within --wait 5. It was running before, so it was left running and the app was not started. The `no-gr00t` recipe is the default minus the GR00T group, passed as a path (`--recipe <path>` is in the contract).

## Tests
```
$ .venv/bin/python -m pytest tests/contract -q   # 30 passed (board states, up, down, status, fixtures)
$ .venv/bin/python -m pytest backend/tests -q   # 105 passed
$ cd sim && ../.venv/bin/python -m pytest tests -q   # 37 passed, 2 skipped
```
