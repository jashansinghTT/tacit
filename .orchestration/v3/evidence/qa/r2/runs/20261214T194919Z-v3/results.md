| Row | Test | Outcome | Why |
|---|---|---|---|
| 674.4 | `test_status_of_a_stack_lists_its_instances` | passed |  |
| 674.4 | `test_the_stacks_api_has_the_ui_s_shape` | passed |  |
| 674.2 | `test_an_unknown_stack_is_a_usage_error` | passed |  |
| 679.5 | `test_demo_status_says_reference_app_and_names_the_licences` | passed |  |
| 679.3 | `test_demo_status_json_keeps_the_v2_shape` | passed |  |
| 679.3 | `test_a_second_demo_up_starts_nothing` | skipped | Skipped: starts or stops models: only the chip owner runs it (QA_HARDWARE_OWNER=1) |
| 675.2 | `test_the_list_has_the_policies_and_only_robotics_models` | passed |  |
| 675.3 | `test_verified_and_unverified_look_different` | passed |  |
| 675.4 | `test_list_and_tt_model_list_agree` | passed |  |
| 675.UI | `test_the_api_lists_the_same_rows` | passed |  |
| 676.4 | `test_dry_run_shows_tt_s_plan_and_starts_nothing` | failed | AssertionError: ╭─ ✗ No free chip for changh95/diffusion-planner-p150 ─────────────────────────╮
  │                                                                              │
  │  It needs 1 chip; chip 0: vision (tt-robotics/cohost-vision); chip 1:        │
  │  speech (jashansinghTT/cohost-speech-blackhole); chip 2: llm                 │
  │  (jashansinghTT/gpt-oss-20b-blackhole-fast); chip 3: xvla-base-p150          │
  │  (changh95/xvla-base-p150).                                                  │
  │  Nothing was started.                                                        │
  │  → Free chip 0: tt robotics stop vision                                      │
  │  → Free chip 1: tt robotics stop speech                                      │
  │  → Free chip 2: tt robotics stop llm                                         │
  │  → Free chip 3: tt robotics stop xvla-base-p150                              │
  │  → See what runs: tt robotics status                                         │
  │                                                                              │
  ╰──────────────────────────────────────────────────────────────────────────────╯
  
assert 1 == 0
 +  where 1 = Result(argv=['tt', 'robotics', 'serve', 'changh95/diffusion-planner-p150', '--dry-run', '--offline', '--yes'], code=1,...                   │\n╰──────────────────────────────────────────────────────────────────────────────╯\n', seconds=1.1).code |
| 676.3 | `test_unverified_without_a_terminal_is_refused_with_exit_2` | failed | AssertionError: ╭─ ✗ No free chip for changh95/diffusion-planner-p150 ─────────────────────────╮
  │                                                                              │
  │  It needs 1 chip; chip 0: vision (tt-robotics/cohost-vision); chip 1:        │
  │  speech (jashansinghTT/cohost-speech-blackhole); chip 2: llm                 │
  │  (jashansinghTT/gpt-oss-20b-blackhole-fast); chip 3: xvla-base-p150          │
  │  (changh95/xvla-base-p150).                                                  │
  │  Nothing was started.                                                        │
  │  → Free chip 0: tt robotics stop vision                                      │
  │  → Free chip 1: tt robotics stop speech                                      │
  │  → Free chip 2: tt robotics stop llm                                         │
  │  → Free chip 3: tt robotics stop xvla-base-p150                              │
  │  → See what runs: tt robotics status                                         │
  │                                                                              │
  ╰──────────────────────────────────────────────────────────────────────────────╯
  
assert 1 == 2
 +  where 1 = Result(argv=['tt', 'robotics', 'serve', 'changh95/diffusion-planner-p150', '--offline'], code=1, out='', err='╭─ ✗ No ...                  │\n╰──────────────────────────────────────────────────────────────────────────────╯\n', seconds=0.99).code |
| 676.3 | `test_answering_no_in_a_terminal_serves_nothing` | failed | AssertionError: ╭─[0m[1;31m ✗ No free chip for changh95/diffusion-planner-p150 [0m[1;31m────────────────────────[0m[1;31m─╮[0m
  [1;31m│[0m                                                                              [1;31m│[0m
  [1;31m│[0m  It needs 1 chip; chip 0: vision (tt-robotics/cohost-vision); chip 1:        [1;31m│[0m
  [1;31m│[0m  speech (jashansinghTT/cohost-speech-blackhole); chip 2: llm                 [1;31m│[0m
  [1;31m│[0m  (jashansinghTT/gpt-oss-20b-blackhole-fast); chip 3: xvla-base-p150          [1;31m│[0m
  [1;31m│[0m  (changh95/xvla-base-p150).                                                  [1;31m│[0m
  [1;31m│[0m  [33mNothing was started.[0m                                                        [1;31m│[0m
  [1;31m│[0m  [36m→ Free chip 0: tt robotics stop vision[0m                                      [1;31m│[0m
  [1;31m│[0m  [36m→ Free chip 1: tt robotics stop speech[0m                                      [1;31m│[0m
  [1;31m│[0m  [36m→ Free chip 2: tt robotics stop llm[0m                                         [1;31m│[0m
  [1;31m│[0m  [36m→ Free chip 3: tt robotics stop xvla-base-p150[0m                              [1;31m│[0m
  [1;31m│[0m  [36m→ See what runs: tt robotics status[0m                                         [1;31m│[0m
  [1;31m│[0m                                                                              [1;31m│[0m
  [1;31m╰────────────────────────────────────────── |
| 676.UI | `test_the_api_asks_before_an_unverified_bundle` | passed |  |
| 676.UI | `test_the_api_refuses_what_it_cannot_serve` | passed |  |
| 677.2 | `test_status_json_has_the_stable_shape` | passed |  |
| 677.1 | `test_one_row_per_model_with_the_chips_docker_gave_it` | passed |  |
| 677.1 | `test_every_ready_endpoint_answers` | passed |  |
| 677.UI | `test_the_api_shows_the_same_rows` | passed |  |
| 677.UI | `test_logs_of_a_model_and_of_a_co_host_member` | passed |  |
|  | `test_logs_of_nothing_says_where_to_look` | passed |  |
| 677.4 | `test_a_member_in_a_long_request_is_busy_then_ready` | skipped | Skipped: sends sustained requests or trains: QA_LOAD=1 includes it |
| 680.3 | `test_the_chips_api_names_every_holder` | passed |  |
| 680.6 | `test_train_lists_its_tasks` | passed |  |
| 680.UI | `test_the_train_api_lists_the_same_tasks` | passed |  |
| 680.2 | `test_a_short_cpu_run_checkpoints_and_plays_back` | skipped | Skipped: sends sustained requests or trains: QA_LOAD=1 includes it |
| 682.2 | `test_spec_reads_the_running_policy` | passed |  |
| 682.UI | `test_the_spec_api_is_the_same_document` | passed |  |
|  | `test_spec_of_an_endpoint_that_does_not_answer_says_so` | passed |  |
| 683.1 | `test_check_passes_and_reports_shape_and_timing` | passed |  |
| 683.3 | `test_the_printed_curl_works_when_pasted` | passed |  |
| 683.2 | `test_a_missing_camera_fails_naming_it` | passed |  |
| 683.2 | `test_a_wrong_state_width_fails_naming_it` | passed |  |
| 684.1 | `test_a_short_bench_splits_the_latencies_and_gives_the_control_rate` | passed |  |
| 683.UI | `test_check_through_the_api_is_a_job_running_the_shown_command` | passed |  |
| 685.3 | `test_without_a_task_check_it_is_a_smoke_test_and_claims_nothing` | skipped | Skipped: QA_SIM_POLICY_URL is not set (a CPU reference policy server) |
| 685.1 | `test_full_episodes_with_a_task_check` | skipped | Skipped: QA_SIM_POLICY_URL is not set (a CPU reference policy server) |
| 685.3 | `test_a_policy_the_scene_cannot_drive_is_refused_before_any_predict` | passed |  |
| 686.1 | `test_a_dataset_that_fits_validates[lerobot-v3-droid]` | passed |  |
| 686.1 | `test_a_dataset_that_fits_validates[ros2-droid]` | passed |  |
| 686.1 | `test_a_lerobot_mismatch_names_each_field` | passed |  |
| 686.1 | `test_a_ros2_mismatch_names_each_field_and_map_pairs_them` | passed |  |
| 686.1 | `test_convert_writes_a_dataset_that_validates` | passed |  |
| 686.1 | `test_a_dataset_against_the_served_policy` | passed |  |
| 686.2 | `test_finetune_says_why_not_and_what_a_job_needs` | passed |  |
| 686.UI | `test_the_api_validates_as_a_job_running_the_shown_command` | passed |  |
| 675.1 | `test_help_shows_the_stages_in_order` | failed | AssertionError: Reference app: ['demo', 'ui', 'home'] not in the order ['demo', 'ui']
assert ['demo', 'ui', 'home'] == ['demo', 'ui']
  
  Left contains one more item: 'home'
  Use -v to get more diff |
|  | `test_every_listed_verb_has_its_own_help` | passed |  |
|  | `test_a_usage_error_exits_2` | passed |  |
|  | `test_version_is_quick` | passed |  |
|  | `test_an_old_top_level_name_says_its_new_name_once` | passed |  |
| U4 | `test_the_first_screen_orients_a_newcomer` | passed |  |
| U4 | `test_over_ssh_the_first_screen_says_how_to_reach_the_app` | passed |  |
| U4 | `test_the_first_screen_json_is_the_contract` | passed |  |
| U4 | `test_help_is_still_the_full_help` | passed |  |
| U1 | `test_status_names_the_app_a_person_reaches` | passed |  |
| U1 | `test_home_says_which_home_and_which_app` | passed |  |
| U1 | `test_ui_starts_nothing_when_an_app_answers` | passed |  |
| U3 | `test_serve_onto_a_held_chip_is_refused_before_anything_starts` | passed |  |
| U3 | `test_with_nothing_asked_it_picks_a_free_chip_or_lists_every_holder` | passed |  |
| U3 | `test_the_api_preflight_and_post_serve_say_the_same` | passed |  |
| U5 | `test_the_short_verbs_and_the_long_form_exist[verb0]` | passed |  |
| U5 | `test_the_short_verbs_and_the_long_form_exist[verb1]` | passed |  |
| U5 | `test_the_short_verbs_and_the_long_form_exist[verb2]` | passed |  |
| U5 | `test_the_demo_help_lists_the_short_verbs` | passed |  |
