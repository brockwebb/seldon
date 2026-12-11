# SEL-227 Part A: seam 9 (eligibility) re-read before building it. REFUTED, Part B not built.

**Date:** 2026-12-11. **By:** the SEL-227 session, on the base (`74b83474`, plus only this task's plan note), before
any code change. **Governing:** plan `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`
item 9 and its rule that a landed seam changes the costs of the ones after it, so this item's numbers are re-read
first; AD-041-R7.

## What was measured, and how

The plan's item 9 moves `evaluate`'s git reads to the pass: c1 `is_tracked` (`git ls-files --error-unmatch`), c11
`worktree_state` (`git check-ignore`) and c12 `disk_state` → `tree_bytes` (`git ls-tree -r -l`). The plan sized the
seam at "about 97 s", which is the **whole** gate seconds of its five tests (SEL-172's JUnit), not the seconds of the
reads it would move.

`count_evaluate_reads.py` (a pytest plugin in this directory) wraps `D.evaluate`, `D.is_tracked`, `D.worktree_state`
and `D.tree_bytes` and counts and times the three reads only while `evaluate` is on the stack. `run_alone.sh` runs
each test in its own pytest process. Three runs, serial, load average 13 to 17 (a busy machine; other dispatched
sessions running). Raw lines: `base_three_runs.jsonl` (15 lines; the counts were identical in all three runs).

## Seconds and calls, the mean of three runs alone

`call s` is the test's call phase (fixture setup excluded); `reads s` is the wall time of the three reads inside
`evaluate`, summed over the test; `max` is the largest of the three runs.

| test (plan number) | runs | call s | `evaluate` calls | candidates | c1 | c11 | c12 | reads s | max | `evaluate` s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_an_allowlist_task_is_launched_with_its_hosts` (3) | 3 | 7.25 | 1 | 1 | 2 | 1 | 1 | 0.106 | 0.112 | 0.110 |
| `test_a_pass_with_nothing_eligible_writes_no_event` (13) | 3 | 6.56 | 2 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.003 |
| `test_a_dirty_tree_refuses_the_candidate_names_the_paths_and_writes_no_event` (14) | 3 | 6.27 | 2 | 2 | 4 | 2 | 2 | 0.194 | 0.207 | 0.226 |
| `test_status_renders_a_non_candidate_without_a_criteria_vector` (17) | 3 | 5.64 | 1 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.002 |
| `test_an_unparseable_declaration_refuses_with_the_grammar_and_status_shows_waits` (`parse_concurrency`) | 3 | 5.03 | 2 | 2 | 4 | 0 | 2 | 0.160 | 0.166 | 0.196 |
| **total** | | **30.75** | 8 | 6 | 10 | 3 | 5 | **0.46** | | 0.54 |

Each candidate evaluation makes four reads at most: c1 asks `is_tracked` **twice** (once for the value it records,
once inside `ok`), c11 once (absent when c10's declaration does not parse) and c12 once. A non-candidate makes none:
`evaluate` returns before c1 (tests 13 and 17 measure zero, as `classification_launch.md` row 17 said).

## The prediction, with bounds

- **Saving if built:** at most the reads themselves, **0.46 s** alone across the five tests (0.49 s at the worst of
  the three runs). Taking them as facts from the pass still asks git once per pass for c11 and c12 and once per
  candidate for c1, so the reachable saving is below that: the second `is_tracked` (5 of 18 reads) and the repeated
  c11/c12 reads in the two two-candidate tests (3 of 18), about **0.1 to 0.2 s**.
- **In gate terms:** SEL-172's gate ran these tests at about 1.5x to 3.2x their alone seconds (row 14: 7.6 alone,
  24.2 gate). At 4x the bound is **under 2 s**.
- **Refuted if** the reads the seam moves account for under 10 test-seconds across those tests. **They account for
  0.46 s alone and under 2 s at any measured gate load: refuted**, by a factor of 5 at least.

## Why the plan's 97 s did not hold

The 97 s is the five tests' whole gate time. Their cost is the pass around `evaluate` (the scaffold project, the
store, the graph, the claim and launch of a child in test 3), not eligibility's git reads: `evaluate` is 0.54 s of
30.75 call-seconds (1.8 %). Seams 1 to 3 had already removed the shares that were cheaper to remove (the probe, the
scaffold build, and the repeated common-directory asking, SEL-192). The rule claims the plan meant to move are
already in-process-testable without this seam: `evaluate` takes the tree as an argument and the three reads are
module functions a test can replace.

## Left for a later task (not built here)

- c1 calls `is_tracked` twice per candidate (`seldon/core/dispatch.py`, `evaluate`, the `c1` dict). Reading it once
  would remove one git call per candidate (about 25 ms each here). No criterion or event would change. Too small to
  be a seam; worth a one-line change in any task that next edits `evaluate`.
