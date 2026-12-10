# 676.1 transcript: a robotics bundle served through tt-robotics serve (X-VLA on chip 3)

Fresh `bash -l`, `source ~/tacit/.orchestration/v3/env.sh`, `tt-robotics` from v3/policy at 5cf9aed (main 617c7f1 merged: core's serve) on PATH, run from /tmp. tt 1.3.0b1, tt-model d121c50. Image tt-model/xvla-base-p150:7861d179766c (cached), weights lerobot/xvla-base@cdb7964e (cached). Verbatim from serve-xvla.log:

```
== 2026-12-10T18:57:20Z (fresh bash -l) $ tt-robotics serve changh95/xvla-base-p150 --device-id 3 --port 21030 --yes
   Running: tt serve changh95/xvla-base-p150 --device-id 3 --port 21030 --yes
  ○ changh95/xvla-base-p150 is not in the model catalog — serving it as a tt-model bundle
✓ Container runtime  docker
✓ Resolving tt-model  d121c50
  ○ Raw output: tt model logs changh95/xvla-base-p150 --follow
  ✓ weights lerobot/xvla-base@cdb7964e  3.5 GB
  ✓ host ready  docker 29.8.0 · tt devices · hugepages
  ✓ image tt-model/xvla-base-p150:7861d179766c
  ✓ container started
  ✓ server started
  ✓ Tenstorrent device opened
  ✓ endpoint answering
╭─ changh95/xvla-base-p150 ready ────────────────────────────────────────────╮
│                                                                            │
│  endpoint  http://127.0.0.1:21030                                          │
│  health    curl http://127.0.0.1:21030/health                              │
│                                                                            │
│  Ready in 19.8s · via tt-model                                             │
│  Logs · tt model logs changh95/xvla-base-p150 --follow                     │
│  Stop · tt model stop changh95/xvla-base-p150                              │
│                                                                            │
╰────────────────────────────────────────────────────────────────────────────╯
→ See what runs: tt model ps
→ Its log: tt model logs changh95/xvla-base-p150 --follow
→ What it takes and returns: tt-robotics spec changh95/xvla-base-p150
→ Send it its demo request: tt-robotics check changh95/xvla-base-p150
→ Measure it: tt-robotics bench changh95/xvla-base-p150
→ Stop it: tt model stop changh95/xvla-base-p150
exit=0 at 2026-12-10T18:57:40Z
```

Then (human-pass-raw.txt, 18:57:47Z): `tt-robotics check http://127.0.0.1:21030 --print` -> ✓ actions 30x20, finite, client 109.33 ms, server 107.24 ms, device 104.07 ms; the printed curl pasted into a shell answered 200 with actions. Note: the ready card's next step `tt-robotics spec changh95/xvla-base-p150` exits 2 ('Cannot look up') until core's `running.resolve` is on main; by URL it works.
