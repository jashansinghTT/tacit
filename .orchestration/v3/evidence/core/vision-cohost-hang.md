# The vision co-host hang on chip 0, and its restart (v3 D28)

2026-12-10, QuietBox 2 (4 × Blackhole p300c, kmd 2.11.0), container `tt-model-cohost-vision-p150` (image
`tt-model/cohost-vision:47e832b6b3ef`, tt-cohost 394f45d, members HaMeR, Gaze-LLE, RF-DETR, VGGT-1B on ports
21000-21003, status 21004), served on chip 0 since 02:22:15 UTC. Times from `date -u`, docker and the container log.

## What was seen

| UTC | What |
|---|---|
| 18:59-19:04 | policy's `bench --load` run sends bursts of concurrent `/predict` to the perception members (lead, D28) |
| 19:01:36 | `tt robotics status`: VGGT `busy` (the co-host's `device_owner` was vggt); the other members ready |
| 19:02:40 | the container's log ends: its last lines are a burst of `POST /predict 200 OK` from six client connections within 6 s |
| 19:06:22 | `tt robotics status`: all four members `down — not answering (no answer in 2 s: a long request, or hung)`; the co-host's status port 21004 times out too |
| 19:07-19:08 | `python -m tt_cohost.launch` (pid 4180684, the container's one process) at 100% CPU (one thread); connections piled up from three clients: the app on :18714 (not ours, 8), our reference app on :8710 (4), another session's uvicorn (4); nothing new in the log |
| 19:08 | reported to the lead; lead confirmed independently at 19:08:49 and decided the restart (D28, 19:09) |
| 19:17:29 | still the same (`vision-cohost-before.txt`: five ports time out after 3 s, log still ends 19:02:40) |

## What was run (all through tt; speech, gpt-oss and the :8710 app untouched)

| UTC | Command | Result |
|---|---|---|
| 19:17:52 | `tt robotics stop vision` → `tt model stop tacit/cohost-vision` | refused by tt-model: "tacit/cohost-vision is not a pulled container package (nor a container manifest path)". A locally built co-host stops by its manifest path; `stop`'s target was tt's listed name (bug, fixed: see below) |
| 19:18:12 | `tt model stop ~/.tacit/build/cohost-vision/tt_kernel_manifest.json` (the manifest this container was served from: same image tag) | "killed — mesh reset ran", 2m 42s: the server did not exit on SIGTERM, tt-model force-killed it and ran `tt-smi -r` on chip 0; it warns that a force-killed teardown can leave the device needing a host reboot if the next boot hangs early (it did not) |
| 19:21:02 | `tt robotics serve ~/.tacit/build/cohost-vision/tt_kernel_manifest.json --device-id 0 --port 21000 --profile p150` (→ `tt serve …`) | container started 19:21:03; weights and image present; tt could not follow this local package's boot ("no container to follow") and returned after 1.3 s, exit 0 |
| 19:21:35 | all five ports answer 200 (polled every 10 s) | 32 s after the container started; the co-host's status: hamer 21000, gaze 21001, rfdetr 21002, vggt 21003 all `ready`, `device_owner` none |
| 19:21:51 | `tt robotics status` | the four vision members `ready` on chip 0 at their usual ports; speech and gpt-oss `ready` with 17 h uptime (untouched); chip 3 free |

Files: `vision-cohost-before.txt`, `vision-cohost-stop.txt`, `vision-cohost-serve.txt`, `vision-cohost-after.txt`.

## Finding for tt-cohost's owner (through the user)

A tt-cohost group can stop answering entirely under bursts of concurrent requests to its members: after a burst of
concurrent `/predict` (several clients, several members of the same co-host), the host process sat at 100% CPU on one
thread, every member's HTTP port and the co-host's own status port stopped answering, nothing more was logged for 15
minutes, and the process did not exit on SIGTERM (it had to be killed). It did not recover by itself. Clients should
keep at most one request in flight per member (D28 caps our loaded benches that way), but the runtime should not wedge:
a hung status port also hides what is wrong. Seen with tt-cohost 394f45d on Blackhole p150 (one chip of a p300c),
tt-metal v0.79.0-dev20260907.

## Fixed in TT-Robotics because of this

- `tt robotics stop`/`logs` for a locally built package now use the manifest path the reference stack served it from
  (tt-model stops a local package only by that path); a Hub bundle keeps tt's name.
- `status` says "no answer in 2 s: a long request, or hung" for a time-out, so a wedged co-host reads as what it is.
