# SEL-204 ADDENDUM 02 step 3: the two guard-probe tests, alone, three times each, on this branch and on its base

Run on 2026-12-10 (UTC) by a `/tmp` runner script (each run: `PYTHONPATH=<tree> python -m dotenv -f .env run --
python -m pytest <target> -q -p no:cacheprovider`, so each tree tests its own code). "load" is `sysctl -n vm.loadavg`
(1, 5 and 15 min) read just before the run.

- **branch**: this worktree (`worktree-parsed-painting-phoenix`): SEL-204's commits cherry-picked onto main
  `10815dab`, plus the ADDENDUM 02 replay-test fix.
- **base**: `8203eaa2`, main's base of the branch whose gate was red, in a detached worktree under `/tmp` (removed
  afterwards).

Targets: `tests/test_sel054_identity_and_controls.py::test_every_installed_limit_refuses_its_planted_request` (the
test that went red in gate_run `0c9fee86`) and the whole of
`tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py` (5 tests, including
`[scaffold_with_a_guarded_directory]`).

| tree | test | run | start (UTC) | load 1/5/15 | outcome |
|---|---|---|---|---|---|
| branch | sel054 planted-request | 1 | 00:11:42Z | 19.07 16.35 18.20 | 1 passed in 66.18s |
| branch | sel054 planted-request | 2 | 00:12:51Z | 24.88 18.95 19.05 | 1 passed in 47.53s |
| branch | sel054 planted-request | 3 | 00:13:40Z | 20.63 18.73 18.96 | 1 passed in 43.44s |
| branch | sel184 file | 1 | 00:14:25Z | 16.53 17.90 18.64 | 5 passed in 57.44s |
| branch | sel184 file | 2 | 00:15:24Z | 15.70 17.32 18.37 | 5 passed in 68.89s |
| branch | sel184 file | 3 | 00:16:34Z | 17.32 17.37 18.30 | 5 passed in 68.24s |
| base | sel054 planted-request | 1 | 00:17:52Z | 18.31 18.09 18.51 | 1 passed in 43.43s |
| base | sel054 planted-request | 2 | 00:18:37Z | 16.88 17.74 18.36 | 1 passed in 49.87s |
| base | sel054 planted-request | 3 | 00:19:28Z | 18.57 18.20 18.50 | 1 passed in 47.68s |
| base | sel184 file | 1 | 00:20:18Z | 15.92 17.46 18.20 | 5 passed in 61.58s |
| base | sel184 file | 2 | 00:21:21Z | 22.03 18.62 18.56 | 5 passed in 98.49s |
| base | sel184 file | 3 | 00:23:02Z | 26.89 21.20 19.56 | 5 passed in 98.81s |

## Reading

All 12 runs are green: green on the branch and green on the base, at loads from 15.7 to 26.9. The red gate ran at a
load of 8 rising to 39. Neither test fails because of this branch's work, so neither file was changed.

The red in gate_run `0c9fee86` (`ok: False`, `failed: []`, only `known_gap` rows) also happened without this
branch's work, in task `e51134eb`'s gate at 2026-12-09T13:51:22Z (`worktree-twinkly-herding-teacup`). It is a
failure of the real guard probe inside the whole-suite gate, not a failure of SEL-204, and should be filed against
the guard probe.
