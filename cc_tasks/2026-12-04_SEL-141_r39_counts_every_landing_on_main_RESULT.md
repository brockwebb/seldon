# RESULT: SEL-141, R39 counts every landing on main

**Task:** SEL-141 (`61c9757c`). **Branch:** `worktree-snappy-crafting-meerkat`.
**Commits:** `2a3d0160` (Part A: the change, its tests, ADDENDUM 29 and the R39 amend event), then this RESULT (with a
docstring rewrap of `full_pass_evidence` to 120 columns; no code change).
**Addenda:** none (no `*SEL-141*ADDENDUM*.md` exists).

Recall used: none

Spend: 83,079 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 517.8 s), against the 250k
estimate.

## Red first

`tests/test_sel141_r39_counts_every_landing.py`, 17 tests, run on the base (`f83ead56`) before any change:
**6 failed, 11 passed**. The six failures are the finding, two per reader, one per non-`merged` landed outcome:

- `test_merged_after_counts_a_landing_under_another_outcome[return_unfiled]` and `[parts_not_in_merge]`
  (`merged_after` returned False);
- `test_a_landing_on_a_passing_full_gate_clears_the_red[return_unfiled]` and `[parts_not_in_merge]`
  (`_merged_on_full_pass` False, `main_red` still held);
- `test_the_schedule_is_due_at_once_after_a_red_run_and_a_landing[return_unfiled]` and `[parts_not_in_merge]`
  (`scheduled_due` returned None).

The 11 that passed pin what must not change: `merge_blocked` and `session_failed` do not count for either exit, a
landing before the red run does not count, a scoped or failing full gate does not clear the red, and the parametrised
set is exactly SEL-135's two other outcomes.

## Part A, item by item

**Step 2, the two readers.** `seldon/core/gate_plan.py` imports `finish_landed` from `seldon.core.stations` at module
load (not a copy of the tuple). `stations` imports only `criteria` and `timestamps` at load, so the module docstring's
"imports no dispatcher module at load" still holds. `merged_after` and `_merged_on_full_pass` call it; their docstrings
say "landed" and cite ADDENDUM 29.

Every other `merged` in `gate_plan.py`, read and classed:

| Line (after) | Text | Rule | Changed? |
|---|---|---|---|
| 341 | comment on `_EVENT_FINISHED`, "the dispatcher's merged finish" | R39's | prose only: "the dispatcher's finish" (the constant names every finish, not only merged ones) |
| 371-372 | `full_pass_evidence` docstring, "R39's second exit reads it of a merged finish" | R39's (and R41's for the SEL-125 half) | R39 half now says "landed finish (SEL-141)"; the R41 half, "`return_unfiled (merged)`", is R41's wording and left |
| 417-418, 424 | `scheduled_due` docstring and reason, `main_red_merged: a task merged after ...` | R39's | prose says "a task's branch landed on main"; the reason **code** `main_red_merged` is left, because recorded scheduled runs carry it and `test_sel055_scheduled_gate.py:89,399` pin it |
| 985 | `evidence` docstring, "the `gate_run` it merged on" | R26's (a merge record's evidence) | left: it describes the merge act, not an outcome test |

There was no other `outcome == "merged"` test in the module.

**Step 3, the decision.** `docs/design/AD-034_ADDENDUM_29_r39_counts_every_landing_on_main.md`, amendment 29.1. The
task named ADDENDUM 28; 28 was taken by SEL-139 Part B (`0dad5d72`, a Stop gate that deferred its full tier is not
merge evidence), so this is **29**, which was free on `main`. Following ADDENDUM 27 and 28, it is also registered as an
amend event of `seldon:AD-034-R39`: `docs/decisions/register/pending/00001_9031f227169dea28_seldon-ad-034-r39_amend.yaml`,
decided by `cc:61c9757c`. The `Touches` header names the ADDENDUM 28 filename; the file written is the 29 one.

**This task did not** change `qc.py` or `optimistic.reading`'s merged-vs-blocked baseline (AD-037-R9),
`completion_gate.MERGED_FINISH_OUTCOMES`, or any sweep.

## Acceptance

`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel141_r39_counts_every_landing.py
tests/test_sel041_gate_plan.py tests/test_sel062_part_a.py tests/test_sel062_part_b.py tests/test_sel062_part_c.py -q
-p no:cacheprovider`, run with `tests/test_sel055_scheduled_gate.py` and `tests/test_sel135_landed_sweep_and_finish_path.py`
added: **139 passed** in 342 s. `pyflakes` clean on both changed Python files. The station's run of the Part's checks
at `part-complete` passed.

## Full suite

`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider -n 6`,
detached and polled to its EXIT line: **5,334 passed, 8 skipped, 0 failed, 2,164 s (36.1 min), EXIT=0**.

## Limits stated, not fixed

- Applying the rule to history: the next read of `main_red` over seldon's store now lets a past `return_unfiled` or
  `parts_not_in_merge` finish on a passing full gate clear a red that preceded it, and `merged_after` now counts such
  a finish. That is the ruling's intent (ADDENDUM 29 §4); no store was replayed here to say whether seldon's current
  red/green reading changes.
