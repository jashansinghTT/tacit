# DEVSTACK-682 `tt robotics spec`: human pass

Same shell setup as 681-human.md; raw output in `human-pass-raw.txt`.

| # | Done means | What I did | Result |
|---|---|---|---|
| 682.1 | With N1.5, N1.6 or N1.7 served: the right cameras, state, actions, horizon (1 camera/16 for N1.5-1.6; 2 cameras x 2 frames/40 for N1.7) | No GR00T serves here (N1.7, N1.6 stall at load: `bundles-on-qb2.md`). From each bundle's recorded /info, 18:44:43-44Z `tt-robotics spec --recorded tests/fixtures/policy/<bundle>`: N1.5 `ego_view` 1 frame, state/actions left_arm 7, right_arm 7, left_hand 6, right_hand 6, 16 per chunk; N1.6 `ego_view_bg_crop_pad_res256_freq20` 1 frame, + waist 3, 16 per chunk; N1.7 `exterior_image_1_left`, `wrist_image_left` 2 frames [t-15, t] steps, landscape 1.686-1.814 (16:9), validated at 320x180, eef_9d 9, gripper_position 1, joint_position 7, 40 per chunk, instruction 2000 chars / 51 tokens. | recorded: PASS; served: NOT RUN (no GR00T starts here) |
| 682.2 | `--json` stable and documented | Shape in docs/POLICY-SERVER.md ("What the commands print with --json") and CONTRACT 2; `test_spec_cli_prints_the_inputs`, `test_spec_of_a_recording` read it. | PASS |
| 682.3 | No policy running -> says so and points to `tt robotics serve` | 18:43:57Z `tt-robotics spec` -> card "No policy given … → Or serve one: tt robotics serve changh95/GR00T-N1.6-3B-p150", exit 1. (With core's `running.resolve` merged, the no-argument case resolves the one running policy first.) | PASS |
| 682.4 | No per-version GR00T code | `test_the_library_has_no_per_model_code` (AST of the library; only the X-VLA adapter exempt). | PASS |
| 682.5 | Tests use recorded `/info` from each bundle | `test_spec_reads_each_gr00t_version_from_its_info` (N1.5, N1.6, N1.7), `test_xvla_through_the_adapter_is_reduced_and_says_so`. | PASS |
| 682.UI | Spec tab of a running policy | `GET /api/robotics/spec?model=` built (`robotics/policy/api.py`); the tab is ui's. | API: PASS (tests); UI: ui card |
