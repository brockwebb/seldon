## ensure_installed (port: hooks)

- share of the call phase, per file (six workers): median 3.48%, ratio of sums 5.32% (59.84 of 1124.8 s), range 2.58% to 15.38%
- reach net of subject files: 6307 gate s
- suite estimate, gate test-seconds: 220 (median), 336 (ratio of sums), 163 to 970 (extremes)
- alone estimate (gate / 2.05): 107 to 163 s
- measured alone in tests/test_dispatch_launch.py, serial: 11.45 s of 76.77 call-seconds

## discarded git status at the branch-only tree_state sites (port: workspace)

- share of the call phase, per file (six workers): median 2.32%, ratio of sums 2.33% (26.24 of 1124.8 s), range 1.38% to 4.42%
- reach net of subject files: 6344 gate s
- suite estimate, gate test-seconds: 147 (median), 148 (ratio of sums), 88 to 280 (extremes)
- alone estimate (gate / 2.05): 72 to 72 s
- measured alone in tests/test_dispatch_launch.py, serial: 3.21 s of 76.77 call-seconds

## check-in stations in passes, stand-in-able part (port: stations)

- share of the call phase, per file (six workers): median 0.14%, ratio of sums 0.19% (1.93 of 1014.8 s), range 0.05% to 0.46%
- reach net of subject files: 6667 gate s
- suite estimate, gate test-seconds: 10 (median), 13 (ratio of sums), 3 to 31 (extremes)
- alone estimate (gate / 2.05): 5 to 6 s
- measured alone in tests/test_dispatch_launch.py, serial: 0.43 s of 76.77 call-seconds

## release in passes (port: release)

- share of the call phase, per file (six workers): median 0.33%, ratio of sums 0.49% (5.51 of 1124.8 s), range 0.14% to 1.71%
- reach net of subject files: 6294 gate s
- suite estimate, gate test-seconds: 21 (median), 31 (ratio of sums), 9 to 108 (extremes)
- alone estimate (gate / 2.05): 10 to 15 s
- measured alone in tests/test_dispatch_launch.py, serial: 1.30 s of 76.77 call-seconds

Release in passes: its time is `_config_readable_again`'s `config_path`, the pass's first ask of the git common directory (25 ms; stub_launch_cprofile.txt and the callees in prediction.md); the next `config_path` asks it if this one does not (SEL-192's per-pass memo), so a stand-in moves it, it saves about 0.002 s a pass.
