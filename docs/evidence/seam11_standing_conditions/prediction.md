# SEL-239 Part A: seam 11 (standing conditions and pass entry) re-read before building it. REFUTED, Part B not built.

**Date:** 2026-12-13. **By:** the SEL-239 session, on the base (`684a8835`, plus only this task's `Filed as` cell,
`60131593`), before any code change. **Governing:** plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` item 11 and its rule that a
landed seam changes the costs of the ones after it, so this item's numbers are re-read first; AD-041-R7; SEL-227's and
SEL-238's lesson that the plan's seconds for items 9 to 12 are the tests' whole gate time, so the bound is set on the
reads the seam moves.

## What was measured, and how

The plan's item 11 makes `_stop_already_observed`, `_lease_acquisition_already_refused` and `dispatch_once`'s early
refusals rules over the last events: the caller would read the store and the files and pass the facts in. The reads
the seam would move are:

- **the two suppressions** (`seldon/commands/dispatch.py` `_stop_already_observed`, `_lease_acquisition_already_refused`):
  the event-store read in `_last_payload` (`read_events`), and the STOP file's `stat`;
- **pass entry's early refusals**, the reads before the lease that decide them: `D.api_key_present` (the environment),
  `D.present_stop` (the stop files' existence, through `config_path`'s anchor), `_standing_cleared` (the api-key state
  file and the stuck-state file), `_config_readable_again` (the config-unreadable state file);
- **the commit gate's check**, `hooks.ensure_installed` (about eight git calls: `toplevel`, then `status`'s config
  reads). Counted as an upper bound only: it is not a rule over the last events, and it writes (it installs the hook
  when git is not pointed at it), so it would stay in the shell whichever way the refusal is written.

`measure_plugin.py` (a pytest plugin in this directory, SEL-238's form) wraps each of them at module level; the store
read is charged only while one of the two suppressions is on the stack. Outside them it times, for context and not as
moved, `_dispatch_once`, `_open_project`, `load_dispatch_config`, the pass lease attempt, `_emit`, `_record_outcome`
and what a held lease does after its refusal. `run_alone.sh` runs each test in its own pytest process. Three runs,
serial, load average about 7 to 8.5. Raw lines: `base_three_runs.jsonl` (15 lines) and `base_three_runs_durations.txt`
(pytest's call-phase seconds). The counts were identical in all three runs.

## Seconds and calls, the mean of three runs alone

`call s` is the test's call phase (pytest `--durations`). `store reads s` is `_last_payload` inside the two
suppressions (plus the STOP `stat` for test 10); `entry reads s` the four pass-entry reads above; `gate check s`
`ensure_installed`; `upper s` their sum; `pass s` `_dispatch_once` whole.

| test (plan number) | call s | passes | suppression calls | store reads s | entry reads s | `ensure_installed` calls | gate check s | upper s | pass s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_disabled_writes_no_event_and_launches_nothing` (9) | 0.20 | 1 | 0 | 0.0000 | 0.034 | 0 | 0.000 | 0.034 | 0.118 |
| `test_a_stop_file_is_observed_once_per_appearance` (10) | 0.30 | 2 | 2 | 0.0015 | 0.060 | 0 | 0.000 | 0.061 | 0.194 |
| `test_a_held_lease_is_refused_once_per_acquisition_and_not_once_per_pass` (19) | 2.85 | 6 | 6 | 0.0013 | 0.196 | 6 | 1.495 | 1.693 | 2.756 |
| `test_the_refusal_names_the_acquisition_it_is_about` (20) | 0.62 | 1 | 1 | 0.0007 | 0.039 | 1 | 0.275 | 0.315 | 0.510 |
| `test_a_second_acquisition_is_refused_again_because_the_condition_changed` (21) | 2.03 | 4 | 4 | 0.0011 | 0.144 | 4 | 1.055 | 1.200 | 1.936 |
| **total** | **6.00** | 14 | 13 | **0.0046** | **0.473** | 11 | 2.825 | **3.30** (3.44 worst run) | 5.51 |

Of the entry reads, `_config_readable_again` is 0.375 s (14 calls, about 27 ms each, nearly all `config_path`'s
worktree anchor) and `present_stop` 0.095 s; `api_key_present` and `_standing_cleared` are under 4 ms together. The
two suppressions' own logic is under 0.1 ms a call: their whole time is the store read, and the store in these tests
holds a handful of events.

Outside what the seam moves, the held-lease passes spend 1.30 s in `_push_unless_tried` (tests 19, 20, 21) and 0.83 s
in `_open_project` across all five.

## The prediction, with bounds

- **Saving if built:** at most the reads themselves. The reads the rules are over (the store and the STOP `stat`)
  are **0.005 s** across the five tests. With every pass-entry read counted, **0.48 s**. With the commit gate's git
  check counted too, an upper bound the seam would not reach, **3.30 s** (3.44 s in the worst run). Passing facts in
  moves these reads to the caller; it does not remove them, so the reachable saving is near **zero**.
- **The whole tests:** the five tests' call phases now sum to **6.00 s** alone. Even if all five vanished, the saving
  alone would be under the bound.
- **In gate terms:** SEL-172's gate ran these tests at 1.3x to 4.1x their alone seconds (`classification_launch.md`
  rows 9, 10, 19, 20, 21: 2.1 → 2.7, 1.8 → 3.0, 4.9 → 20.3, 2.5 → 4.6, 3.6 → 11.7). Applied per test, the store and
  entry reads become about **1.5 s**. The loose upper bound with the gate check becomes about 11.6 s, but the gate check
  is not moved (above), so it does not count against the bound.
- **Refuted if** the reads the seam moves account for under 10 test-seconds across those tests now. **They account for
  0.005 s (store) to 0.48 s (all pass-entry reads) alone, and about 1.5 s at the gate's measured load: refuted**, by a
  factor of 20 alone at the widest reading of "moved".

## Why the plan's 45 s did not hold

The 45 s is the five tests' gate time in SEL-172's JUnit (2.7 + 3.0 + 20.3 + 4.6 + 11.7 = 42.3, the plan's "about
45 s"). Alone they took 14.9 s then (2.1 + 1.8 + 4.9 + 2.5 + 3.6); they take 6.0 s now. Seams 1 to 3
removed the probe, the scaffold build and the repeated common-directory asking. Of the 6.0 s, `_dispatch_once` is
5.51 s, and of that the commit gate's check (2.83 s) and the push attempt after a held lease (1.30 s) are most. The
store reads the rules are over are under 5 ms. The rule claims the plan meant to move are cheap to test in a whole
pass already: test 9 and test 10 are 0.2 and 0.3 s.

## Left for a later task (not built here)

- **`hooks.ensure_installed` is 0.25 s a pass** (about eight git calls: `toplevel`, then `status`'s config and
  `rev-parse` reads), asked on every pass before the lease, and 51 % of a held-lease pass here (2.83 of 5.51 s). It is
  a port's question (a pass asking git the same config each time), not a rule seam: a candidate for the release and
  promotion / check-in ordering the plan leaves for after item 12, or for the workspace port's pass scope (SEL-192).
- **`_push_unless_tried` after a held lease** is 0.12 s a pass in these tests (1.30 s across 11 passes).
- **`config_path`'s anchor** costs about 27 ms a call in `_config_readable_again`; the pass asks it several times
  (lease file, stop file, the unreadable-state file).
