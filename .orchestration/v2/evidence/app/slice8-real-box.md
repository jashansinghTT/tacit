# Slice 8: tacit up / down / status on the real box

Step 8 of the card (tacit up reuses running groups and starts the app; tacit down leaves reused groups; a cold
restart of one group) ran on the real box in cli's hardware window, through tt, which runs `tacit up` / `tacit down`
(evidence/cli/hardware.md, hw/H*.txt; Tacit bde4172, the same up/down code as main):

| Card step 8 | cli step | Result |
|---|---|---|
| cold start of the whole stack | H6 `tt launch tacit` | 4 groups served in parallel, vision 36.8 s, speech 2 m 40 s, llm 4 m 17 s, gr00t booting (optional, not waited for), app 5.2 s, exit 0 |
| up reuses what runs | H10 | "already running" in 0.61 s, containers' StartedAt unchanged |
| down --keep-models | H12 | app stopped, 4 groups kept |
| cold restart of one group | H13 | speech stopped; up served speech only (ready 2 m 58 s), the rest unchanged |
| failure rollback | H16 `up --wait 20`, llm absent | stopped only llm (this run started it), others unchanged, card, exit 1 |
| down leaves reused groups | H17 | llm served outside Tacit left serving; the rest stopped |

Findings from those steps, fixed in 7c8bd21 (on main): the tt-model row shown twice (H6), `tacit up` named in up's
card under tt (H16), no line for a group down left running when up never recorded it (H17).

## tacit status --json matches reality (2026-11-30 20:35Z, read-only)
`TACIT_HOME=~/.tacit tacit status --json` (v2/app = main 6bfe983) against the live stack:

```
ready False degraded True docker True app {'running': False, 'pid': None, 'url': None, 'healthy': False}
  vision ready [0] tt-model-cohost-vision-p150 started_by_tacit False  [hamer, gaze, rfdetr, vggt ready]
  speech ready [1] tt-model-cohost-speech-blackhole-p150 started_by_tacit False  [whisper, s2pro, music3 ready]
  llm ready [2] tt-model-gpt-oss-20b-blackhole-fast-p150 started_by_tacit False  [llm ready]
  gr00t absent [3] tt-model-gr00t-n1.7-3b-p150-default started_by_tacit False  [gr00t not ready]
$ docker ps (tt-model-*)
tt-model-cohost-speech-blackhole-p150     Up 29 minutes
tt-model-cohost-vision-p150               Up 29 minutes
tt-model-gpt-oss-20b-blackhole-fast-p150  Up 38 minutes (unhealthy)
$ curl :8710/api/health -> connection refused
```

Matches: three groups up and answering (served by cli with `tt serve` at the end of H17, so not started by Tacit),
no GR00T container, no app. `ready` is false because the app is not running; `degraded` because the optional GR00T is
not ready. Docker's own healthcheck calls the llm container unhealthy while `/v1/models` answers; Tacit judges by the
recipe's health URL, so llm is ready (the bundle's docker healthcheck is not Tacit's).
