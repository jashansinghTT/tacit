# 685.UI: the Sim tab's served loop on the real API, as a person on the pages

When: 2026-12-10, 23:23:48-23:24:07 UTC (no hold window open; qa's chips 0-2 window ended 23:04). Where: main's backend
at `65ff49a` (train's served loop `7f0e3cc`, core's kept results `23e769f`) on :8740, main's venv, scratch home
`/tmp/ui-main-home.Pf2S`, my build of `v3/ui` `4955300`. `sim685.mjs`, its log `run.txt`. The full loop ran against
train's CPU reference server (`python -m tt_robotics_sim.serve` with a Robot Lab policy, http://127.0.0.1:21053, no
chip; train started it at 23:04:41; I told train at 23:24 that I was done, so it can stop it); X-VLA's part read only its `/info`.

| When (UTC) | Page, what it showed | Command (job.cli) | Screenshot |
|---|---|---|---|
| 23:23:48-49 | X-VLA's Sim tab, 1 episode: "xvla-base-p150 needs what the simulated scene cannot give … Nothing ran."; "What is wrong": "state group 'state' of width 8: the scene supplies joint_position (7), gripper_position (1), eef_9d (9), obs (25); action groups {'actions': 20}: the scene applies joint_position (7) [+ gripper_position (1)] or tcp_delta (3) + yaw_delta (1) + gripper (1)"; "See what it takes: tt robotics spec xvla-base-p150" | `tt robotics sim xvla-base-p150 --episodes 1` | `685-ui-real-xvla-cannot-light.png` |
| 23:23:51 | Models → "A policy server tt did not start": http://127.0.0.1:21053 → Open → `/models/http%3A%2F%2F127.0.0.1%3A21053`, "A policy server tt did not start: status does not list it."; Spec: TT-Robotics reference policy (CPU), full contract, 10 actions per request at 30 Hz, state only | `tt robotics spec http://127.0.0.1:21053` | |
| 23:23:51-56 | Sim, 2 episodes: "Smoke test", where it ran ("the Robot Lab's scene (MuJoCo) on this machine's CPU; the policy at http://127.0.0.1:21053 on cpu"), train's note ("It says nothing about whether the task was done"), the video from `video_url` (320x180, 18 s), each episode: 540 of 540 steps, 108 queries, 0 holds, round trip p50/p95 1/1.4 and 0.4/0.6 ms; metrics: episodes 2, steps 1080, queries 216, failed 0 | `tt robotics sim http://127.0.0.1:21053 --episodes 2` | `685-ui-real-loop-smoke-{light,dark}.png` |
| 23:23:58-24:01 | the task check ticked: "Task check: 2 of 2", each episode "done (1 of 1)" | `tt robotics sim http://127.0.0.1:21053 --episodes 2 --task-check` | `685-ui-real-loop-task-check-light.png` |

Console errors: none, light and dark.

## Verdict

685.UI: PASS. The Sim tab runs a served policy's closed loop from the page and shows what ran (episodes, queries,
round trip, the video), says it is a smoke test unless the task check is asked for, and with it says whether the tasks
were done; a policy the scene cannot drive is told so with the reasons, and nothing runs. Checkpoint playback (the other
half of the row) passed earlier (`../680-ui-human.md`, `../slot-2244/`).

Note: X-VLA's exit 7 still reads "Failed" in the job's status line; its kept result is `{ok: false, error}` with no code,
so the page cannot tell this answer from a breakdown without matching text. A `code` (or `kind`) in that JSON would let it
say "Cannot run in this scene", as a non-fitting dataset says "Does not fit".
