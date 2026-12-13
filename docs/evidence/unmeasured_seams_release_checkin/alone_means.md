| File | Runs (s, JUnit test-seconds) | Mean |
|---|---|---|
| test_sel054_identity_and_controls | 249.01, 238.76, 242.20 | 243.32 |
| test_hooks | 62.77, 57.89, 59.29 | 59.98 |
| test_sel043_environment_window | 40.23, 39.99, 39.87 | 40.03 |
| test_sel127_release_pass | 24.31, 24.72, 24.84 | 24.62 |
| test_sel161_a_release_is_promoted_after_the_consumers_gate | 21.97, 22.62, 22.89 | 22.49 |
| test_sel176_an_unreadable_config_value_does_not_stop_promotion | 14.36, 14.26, 14.32 | 14.31 |

| Test | Mean alone s (3 runs) |
|---|---|
| test_a_consumer_with_no_gate_command_is_not_pinned_and_follows_current | 0.71 |
| test_seldons_own_checkout_is_never_pinned_even_when_it_declares_a_gate | 0.67 |
| test_the_stated_times_come_from_seldon_yaml_and_a_bad_value_is_refused | 0.69 |
| test_a_pinned_consumer_whose_status_fails_does_not_hold_seldons_own_head | 0.82 |
| test_a_consumer_whose_configuration_its_release_cannot_read_moves_to_current | 0.84 |
| test_the_kill_switch_is_read_and_nothing_is_promoted_while_it_is_on[disabled] | 1.08 |
| test_a_consumer_pass_promotes_nothing_and_still_names_the_key_and_the_release | 0.68 |
| test_a_dry_run_records_and_promotes_nothing | 1.06 |
| test_a_promotion_with_no_configured_count_removes_nothing_and_says_so | 1.11 |
| test_a_registered_repository_whose_seldon_yaml_does_not_parse_holds_the_candidate | 0.35 |
| test_a_rename_that_fails_otherwise_is_a_held_candidate | 0.24 |
| **sum** | **8.24** |
