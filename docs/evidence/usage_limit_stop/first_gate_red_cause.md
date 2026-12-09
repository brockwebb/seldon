# Why SEL-155's first gate went red, and the fix

## Observed

The first launch's branch (`worktree-robust-sprouting-sphinx`, kept) was blocked `regate_red` on 2026-12-09
(issue `c9463b39`). The full gate (`-n 6`, 5,708 tests, seed 119975542) had one failure:
`tests/test_sel098_optimistic_launch.py::test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge`,
`not settled after 90 s: {'a': 'completed', 'b': 'completed'}`. Task b's supervisor log ended at `merged ...`, and its
worktree lease was still held 90 s after the pass. Source: `logs/dispatch/2026-12-06_SEL-155_..._dispatcher.gate.log`
in the primary checkout.

That test had failed this way in no other gate log in `logs/dispatch/` (SEL-136's failure of it was a different
assertion: `limit_control_failed`).

## Measured

The test was run alone, in `git archive` copies under `/tmp`, with `PYTHONPATH` set to the copy, through dotenv.

| tree | test seconds | pass lease `held_s` |
|---|---|---|
| main (`8194e7a9`) | 69, 70, 69, 72, 57, 57, 55, 53 | 20.2, 19.3, 19.6 |
| branch as first launched, ported onto main | 84, 85, 107, 79, 84, 62, 65, 69, 62 | 24.1, 26.1, 22.5 |

Neither new step in `pass_parallel` (the usage-limit hold, the automatic redrive) explained it on its own. Removing
one at a time gave 57 to 73 s, which was inside the noise.

cProfile of one run each (main against the branch), cumulative seconds:

| function | main | branch | branch with the fix |
|---|---|---|---|
| `decisions.Register.verify` (11 calls) | 20.04 | 45.73 | 17.71 |
| `decisions.Register._verify_pending` | 0.00 | 14.62 | 0.08 |
| `decisions._load_quiet` | 0 calls | 2,875 calls, 14.41 | 0 calls |
| `dispatch_worktree.pass_parallel` | 22.38 | 37.39 | 20.74 |
| `dispatch._usage_limit_holds` (new) | - | - | 0.02 |
| `dispatch._auto_redrive` in the parallel pass (new) | - | - | 0.04 |

## Cause

The branch carries two pending decision records (AD-038-R53, R54) under `docs/decisions/register/pending/`.
`Register._verify_pending` parsed every chain file again after `_verify_chain` had parsed it. So on a branch with a
pending record, every register read paid two whole-register parses. The dispatcher reads the register at every config
load (`optimistic.load_settings` -> `qc.parallel_records`), in the pass and in each supervisor. Under the gate's load
this held b's post-merge round past the test's 90 s settle bound. The SEL-155 code itself costs milliseconds.

Any branch that files a decision record paid this until now.

## Fix

`Register.verify` reads the chain once (`_read_chain`), and both checks use that read. The findings are unchanged.
The red test is `tests/test_loop001_register_seq.py::test_verify_on_a_branch_with_a_pending_record_reads_each_chain_file_once`:
before the fix each chain file was read twice (`register_double_parse_red.txt`).

Hypothesis, stated before the run: `_verify_pending` drops to under 0.5 s, and the pass lease falls back to main's
range. Refuted if the pass stays 22 s or more. Result: interleaved runs, unprofiled:

| tree | test seconds | pass lease `held_s` |
|---|---|---|
| main | 37.8, 36.9, 47.5 | 14.4, 14.2, 17.1 |
| branch with the fix | 37.1, 39.6, 50.3 | 14.5, 14.2, 18.3 |

These runs were faster across the board than the earlier ones, because the machine was less loaded. The comparison
is within each interleaved pair.
