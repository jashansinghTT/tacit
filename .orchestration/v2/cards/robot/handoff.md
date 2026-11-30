# Handoff: robot, M3 (where it is honest)

Branch `v2/robot` at `b330e35` (main merged in). Evidence: `~/tacit/.orchestration/v2/evidence/robot/m3.md`
(+ `m3/`: the real human-export summary, the 60-episode Watch replay, the bridge check). M1 and M2 are merged,
and so is the bridge (3bfd8d8).

## Gate

| M3 item | Result |
|---|---|
| Human demonstration export (S0) with consent | done: `tt tacit export <skill> --format lerobot\|lerobot-v21\|mcap` (route: `POST /exports {source: sk_…}`), no video ever. The real "Place flowers in a vase" skill: 445 frames, valid in all three formats, LeRobot 0.7 loads v3.0 and converted v2.1; withdrawn consent = 409 with the next step |
| ZeroMQ bridge loopback | merged in 3bfd8d8; re-measured: p50 0.73 ms, p99 3.89 ms per step, 499 B |
| DECISIONS 38 Watch | `POST /api/v2/robot/evals/{id}/watch` + the existing `/ws/robot/{run_id}`; done carries `trial.matches/message`. 60 of 60 episodes of M2's real sort2 eval replay to their CSV rows (16 failures among them). In CONTRACT.md 3 and docs/API.md |
| Isaac scripts | `sim/scripts/isaac_env_server.py`, `isaac_eval_client.py`: NOT RUN (no GPU). Their Tacit side (`tacit_sim/bridge/external.py`) is tested bit for bit against MuJoCo |
| GR00T baseline and open-loop check | not run: GR00T's bundle does not boot on this box (DECISIONS 37); code and tests kept, live tests skipped |
| `--source human` (stretch) | not done |
| tests | sim 168+2s (root env and own project with LeRobot), 164+6s (own project, as qa runs it); backend 214+1s, 210+5s without the optional packages; contract 83 (details in m3.md 6) |

## What landed

- sim: `datasets/human.py` (+ ROS 2 geometry_msgs/vision_msgs definitions in `ros2.py`; one-dimensional LeRobot
  features written as floats, which LeRobot requires), `evaluate.episode_job/episode_runner/read_episodes/
  trial_check` and `task.json` kept with every eval, `bridge/external.py` (ExternalEnv, scene_of, MujocoBackend;
  `EpisodeEnv(make_env=)`, `BridgeServer(env=)`), `env.grasp_geometry`, the two Isaac scripts, SIM_CARD/README.
- backend: the `sk_` export route and job, the Watch route and its stream (`lab.watch`, the `trial` on done),
  `tacit export` help.
- docs: API.md (Watch, the demonstration export, the export refusal order, `tacit sim serve|check` and the bridge
  protocol), SPEC F5 items 8-10. CONTRACT.md (in the main checkout, not committed by me): section 3 gains the Watch
  row and the skill export source; section 4 names `tt tacit sim serve|check` and `deploy --status|--stop`.

## For the lead

- The root pyproject `robot` extra still lacks `pyzmq>=25` (app's file): without it `tacit sim serve|check` exit 7.
- CONTRACT.md edits are uncommitted in the main checkout (sections 3 and 4).
- ui: Watch = POST `/api/v2/robot/evals/{id}/watch {split, seed, arm, realtime}` → `{run_id, ws, episode}`; the
  viewer reads `ws` as today; `meta.episode` names the trial; `done.trial.message` is the line to show
  ("matches the evaluated trial" or what differs).
- Disk: robot data in this worktree 3,235 MB → 51 MB; kept each run's best policy and summaries.
