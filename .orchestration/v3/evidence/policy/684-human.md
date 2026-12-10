# DEVSTACK-684 `tt robotics bench`: human pass

Same shell setup as 681-human.md; raw output in `human-pass-raw.txt`, JSON results `bench-xvla-*.json`.

| # | Done means | What I did | Result |
|---|---|---|---|
| 684.1 | A policy served alone: numbers consistent with its model card | No GR00T starts here, so X-VLA on chip 3 (`bundles-on-qb2.md`): 18:57:56Z `tt-robotics bench http://127.0.0.1:21030 -n 100 --control-hz 10` -> client p50 113.8 / p95 127.2 / max 144.0 ms, server 111.9 / 124.9, device (X-VLA's inference) 109.6 / 122.1; 7.86 fresh chunks/s of 30 actions. The card: device parts 7.68 ms/step + 3.63 ms BART; its 4,927 ms served median is on an 8-vCPU EPYC-Rome host where the host-CPU vision encoder takes 4.80 s; here (Ryzen 7 9700X, AVX-512 BF16) the whole call is ~110 ms. Consistent with the card's breakdown (host part dominates; this CPU is ~40x faster at it). | PASS (X-VLA; GR00T NOT RUN: does not start here) |
| 684.2 | `--load` with the perception stack running: degraded numbers and the control rate | LOAD_RESULT | LOAD_STATUS |
| 684.3 | Device time read correctly per server (`timing_ms.device` GR00T, `timing_ms.inference` X-VLA) | Tests on the fixtures (`test_every_bundle_passes_the_device_free_contract_check`: GR00T device = `timing_ms.device`, X-VLA = `timing_ms.inference`); live X-VLA check: device 99.85 ms = its `inference` (server total 102.74). | PASS |
| 684.4 | Repeatable within a stated tolerance across three quiet runs | Stated tolerance: client p50 within ±10 % of the three runs' mean. 18:58:09 / 18:58:23 / 18:58:37Z, 100 queries each on X-VLA: p50 128.73 / 127.99 / 121.42 ms, mean 126.05, largest deviation 3.7 %. p95 (212 / 183 / 178 ms) is not repeatable on this shared box: its 1-min load average rose from 5 to 11 during the runs (other teams' jobs). | PASS (p50, ±10 %) |
| 684.5 | A walkthrough explains the output | The fields and the control-rate formula are in docs/POLICY-SERVER.md ("What the commands print", "How the control rate is worked out"); the walkthrough is docs' card. | formula documented: PASS; walkthrough: docs card |
| 684.UI | Bench tab | `POST /api/robotics/bench` runs `tt robotics bench … --json` as a job (`load` in the body); the tab is ui's. | API: PASS (tests); UI: ui card |
