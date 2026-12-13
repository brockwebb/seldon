| File / test | Tests | Call s | pass | checkin | release | ensure_installed | git | py_child |
|---|---|---|---|---|---|---|---|---|
| tests/test_dispatch_launch.py | 33 | 76.77 | 67.01 (87 %, n=54) | 0.43 (1 %, n=971) | 1.30 (2 %, n=177) | 11.45 (15 %, n=46) | 54.96 (72 %, n=1988) | 0.00 (0 %, n=0) |
| **all** | 33 | 76.77 | 67.01 (87 %, n=54) | 0.43 (1 %, n=971) | 1.30 (2 %, n=177) | 11.45 (15 %, n=46) | 54.96 (72 %, n=1988) | 0.00 (0 %, n=0) |

checkin, entered by (outermost calls):
- environment_now: 0.23 s, 5 calls
- last_premise_review: 0.11 s, 5 calls
- inspect_in_flight: 0.04 s, 11 calls
- inspect: 0.01 s, 55 calls
- load_stations_config: 0.01 s, 232 calls
- premise_review: 0.01 s, 12 calls

release, entered by (outermost calls):
- _config_readable_again: 1.28 s, 53 calls
- _release_step: 0.01 s, 31 calls
- _release_trial: 0.01 s, 29 calls
- running: 0.00 s, 22 calls
- hook_argv: 0.00 s, 23 calls
- session_env: 0.00 s, 11 calls

ensure_installed, entered by (outermost calls):
- ensure_installed: 11.45 s, 46 calls
