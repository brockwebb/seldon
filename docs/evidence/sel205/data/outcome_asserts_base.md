| file | assertion statements | outcomes named |
|---|---:|---|
| tests/test_disp001_launch.py | 3 | launch_failed 3 |
| tests/test_disp002_breaker.py | 6 | breaker_tripped_merged 3, classifier_breaker 3 |
| tests/test_disp003_regate.py | 2 | stop_gate_unpassed 2 |
| tests/test_disp004r_cross_repo_push.py | 1 | session_failed 1 |
| tests/test_dispatch_model_receipt.py | 1 | model_substituted 1 |
| tests/test_dispatch_notify.py | 1 | session_failed 1 |
| tests/test_friction001_registration_premises.py | 2 | database_unavailable 2 |
| tests/test_friction002_auto_mode.py | 2 | classifier_breaker 2 |
| tests/test_friction002_stop_hook_gate.py | 2 | stop_gate_unpassed 2 |
| tests/test_friction002_worktree_only.py | 1 | session_failed 1 |
| tests/test_models.py | 1 | model_substituted 1 |
| tests/test_recall001_registration.py | 1 | session_failed 1 |
| tests/test_sel008_cross_project_waits_and_block_reason.py | 1 | session_failed 1 |
| tests/test_sel024_gate_record.py | 1 | stop_gate_unpassed 1 |
| tests/test_sel034_kept_worktree_events.py | 2 | session_failed 2 |
| tests/test_sel040_interrupted_session_resumed.py | 12 | interrupted 11, interrupted_thrice 1, stop_gate_unpassed 1 |
| tests/test_sel042_stopped_session_never_merges.py | 3 | hard_stopped 2, session_failed 1 |
| tests/test_sel052_held_alarm.py | 1 | stop_gate_unpassed 1 |
| tests/test_sel065_seven_filings.py | 2 | session_stopped 2 |
| tests/test_sel074_four_filings.py | 1 | stop_gate_unpassed 1 |
| tests/test_sel096_withdrawn_lines.py | 2 | session_failed 2 |
| tests/test_sel158_a_passed_estimate_is_a_look_not_a_stop.py | 2 | hard_stopped 2 |

22 files, 50 assertion statements. By outcome: interrupted 11, session_failed 10, stop_gate_unpassed 8, classifier_breaker 5, hard_stopped 4, launch_failed 3, breaker_tripped_merged 3, model_substituted 2, database_unavailable 2, session_stopped 2, interrupted_thrice 1
