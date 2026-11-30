# API acceptance run 20261130T203437Z-api

Base http://127.0.0.1:18714 · git 07914b8 · strict False · preset quick · 6 failed, 29 passed, 2 skipped

| Done | Test | Outcome | Seconds | Reason |
|---|---|---|---|---|
|  | `test_health_has_identity` | passed | 0.0 |  |
|  | `test_box_pipeline_has_setup_and_one_serve_step_per_group` | passed | 0.12 |  |
|  | `test_skill_pipeline_steps_in_order` | passed | 0.01 |  |
|  | `test_jobs_list_filters_and_is_newest_first` | passed | 0.02 |  |
|  | `test_unknown_job_is_a_contract_404` | passed | 0.0 |  |
|  | `test_box_reports_devices_host_and_who_serves` | passed | 0.04 |  |
|  | `test_every_forwarded_verb_exists[status]` | passed | 0.49 |  |
|  | `test_every_forwarded_verb_exists[run]` | passed | 0.62 |  |
|  | `test_every_forwarded_verb_exists[skill]` | passed | 0.65 |  |
|  | `test_every_forwarded_verb_exists[task]` | passed | 0.61 |  |
|  | `test_every_forwarded_verb_exists[dataset]` | passed | 0.43 |  |
|  | `test_every_forwarded_verb_exists[train]` | passed | 0.41 |  |
|  | `test_every_forwarded_verb_exists[eval]` | passed | 0.47 |  |
|  | `test_every_forwarded_verb_exists[export]` | passed | 0.48 |  |
|  | `test_every_forwarded_verb_exists[deploy]` | passed | 0.54 |  |
|  | `test_every_forwarded_verb_exists[sim]` | passed | 0.55 |  |
|  | `test_every_forwarded_verb_exists[jobs]` | passed | 0.63 |  |
|  | `test_every_forwarded_verb_exists[logs]` | passed | 0.53 |  |
|  | `test_every_forwarded_verb_exists[cancel]` | passed | 0.57 |  |
|  | `test_every_forwarded_verb_exists[lesson]` | passed | 0.55 |  |
|  | `test_every_forwarded_verb_exists[audit]` | passed | 0.54 |  |
|  | `test_every_forwarded_verb_exists[open]` | passed | 0.49 |  |
|  | `test_every_forwarded_verb_exists[setup]` | passed | 0.53 |  |
|  | `test_usage_error_exits_2` | passed | 0.47 |  |
|  | `test_app_down_says_how_to_start_it` | passed | 0.51 |  |
|  | `test_json_output_is_only_json` | passed | 1.42 |  |
|  | `test_every_failed_job_carries_a_failure_card` | failed | 0.02 | AssertionError: job_3fce0016: the log holds the error line assert False  +  where False = any(<generator object test_every_failed_job_carries_a_failure_card.<lo |
| 1 | `test_dry_run_plans_four_groups_on_four_chips` | passed | 1.25 |  |
| 1 | `test_second_launch_says_already_running` | skipped | 0.83 | Skipped: the stack is not fully up (QA never starts models; the owner brings it up) |
| 1 | `test_cold_launch_then_stop_only_what_it_started` | skipped | 0.0 | Skipped: starts or stops models: only the chip owner runs this (QA_HARDWARE_OWNER=1) |
| 1 | `test_hardware_plan_on_record[done1]` | passed | 0.0 |  |
| 1 | `test_hardware_plan_on_record[done2]` | passed | 0.0 |  |
| 2 | `test_tacit_status_every_group_ready` | failed | 0.76 | AssertionError: gr00t on chip 3 is absent (blocked_by None) assert 'absent' == 'ready'      - ready   + absent |
| 2 | `test_tt_tacit_status_text_names_each_chip` | failed | 0.75 | AssertionError: chip 3 row says ready:                                  tt tacit                                   ┌────────────┬─────────────────────────────── |
| 2 | `test_tt_model_ps_has_no_endless_starting` | failed | 15.84 | AssertionError: four groups in tt model ps: [{'name': 'tacit/cohost-vision', 'backend': 'model-manager', 'container': 'tt-model-cohost-vision-p150', 'container_ |
| 2 | `test_every_member_answers_its_health_url` | failed | 0.34 | AssertionError: members not answering: {'gr00t': {'status': None, 'error': '[Errno 111] Connection refused'}} assert not {'gr00t': {'status': None, 'error': '[E |
| 2 | `test_app_box_agrees` | failed | 0.14 | AssertionError: /api/box 8/9 healthy; down: ['GR00T N1.7 (chip 3, port 21030)'] assert (8, 9) == (9, 9)      At index 0 diff: 8 != 9   Use -v to get more diff |
