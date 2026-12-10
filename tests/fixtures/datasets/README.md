# Dataset fixtures

Small datasets `tt robotics dataset validate` and `dataset convert` are tested on, written by `make.py`
(`.venv/bin/python tests/fixtures/datasets/make.py`). Frames are flat colours with a moving square and values are
seeded noise: they have the layout of real data, not its content. The policy specs they are checked against are the
recordings in `../policy/`.

| Fixture | Format | Fits | Why it does or does not |
|---|---|---|---|
| `lerobot-v3-droid/` | LeRobot v3.0, 2 episodes x 16 frames, 15 fps | GR00T N1.7 | DROID's cameras (`exterior_image_1_left`, `wrist_image_left`, 16:9) and its `eef_9d` (9), `gripper_position` (1), `joint_position` (7) state and action groups |
| `lerobot-v21-mismatch/` | LeRobot v2.1, 1 x 16, 15 fps | nothing | no wrist camera, a 4:3 exterior frame, `joint_position` 6 wide, no gripper state, no `eef_9d` action |
| `ros2-droid/` | rosbag2 directory (MCAP), 1 x 16, 15 Hz | GR00T N1.7 | the same as `lerobot-v3-droid` as topics (`/<camera>/image_raw/compressed`, `/observation/state/<group>`, `/action/<group>`, `/task`) |
| `ros2-mismatch.mcap` | one MCAP file, 1 x 16, 15 Hz | nothing by name | `/camera/color/image_raw` (64x64 raw `Image`), `/joint_states` (9), `/joint_command` (7), no task topic; `--map` pairs them |
| `lerobot-v3-xvla/` | LeRobot v3.0, 1 x 8, 30 fps | X-VLA | three views named as X-VLA's spec names them (`image`, `image2`, `image3`), `observation.state` (8), `action` (20) |
