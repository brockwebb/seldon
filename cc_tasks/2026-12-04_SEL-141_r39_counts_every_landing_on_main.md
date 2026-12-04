# SEL-141: R39 counts every landing on main, so a return_unfiled or parts_not_in_merge merge makes the scheduled gate due and can clear a red

**Status:** proposed
**Author:** factory OODA-275 (the coordinator's check-in), 2026-12-04, from SEL-135's RESULT, "Limits stated, not fixed", first item.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-04_SEL-135_a_landed_merges_worktree_is_swept_and_a_failure_after_the_session_does_not_lose_its_finish
**Failure class:** paths:seldon:seldon/core/gate_plan.py | seen before: first | cause: AD-034-R39's two readers in `gate_plan.py` test `outcome == "merged"` and not the one landed predicate SEL-135 made, so a merge that landed under another outcome does not count as main moving (record: seldon/core/gate_plan.py:398 and :358) | change: removes the cause | sfv: unclassed
**Governing:** AD-034-R39 as amended (AD-034 ADDENDUM 13, SEL-055, SEL-062: after a merge under closure the scheduled full run is due at once; a merge on a passing full gate clears the red), AD-034-R41 as amended by ADDENDUM 25 and 27 (`parts_not_in_merge`, `return_unfiled (merged)`), SEL-135 (`stations.finish_landed`, `LANDED_OUTCOMES`).
**Prior art:** single source of truth (one definition every reader imports), applied by SEL-135 to five readers; this is the sixth and seventh. Continuous-integration practice that a red mainline is re-tested after any commit lands on it (Fowler, "Continuous Integration", 2006: "every commit should build the mainline on an integration machine").
**Spend:** est. 250k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/gate_plan.py, tests/test_sel141_r39_counts_every_landing.py, docs/design/AD-034_ADDENDUM_28_r39_counts_every_landing_on_main.md
**Parts:** A 1.

## Why

SEL-135 made `stations.finish_landed(payload)` the one test of "this finish landed on main" (`merged`,
`return_unfiled`, `parts_not_in_merge`). Its RESULT left two readers that still test only `merged`:

- `gate_plan.merged_after` (R39's first exit: main is red and a task merged after the red scheduled run, so the full
  run is due at once);
- `gate_plan._merged_on_full_pass` (R39's second exit: a merge whose gate evidence is a passing full gate of the tip
  that became main clears the red).

A `return_unfiled` or `parts_not_in_merge` finish has fast-forwarded main. After one, a red scheduled run describes a
tree that is no longer main, so the schedule should be due exactly as after a `merged` finish, and such a finish on a
passing full gate is the same evidence of a green main. SEL-125 already reads `full_pass_evidence` of a
`return_unfiled (merged)` finish for R41, so the evidence predicate is shared already and only the outcome test is
not. Seldon's event store holds 5 `return_unfiled` finishes at the time of filing (count of `"outcome":
"return_unfiled"` in `.git/seldon/events.jsonl`, 2026-12-04T18:2xZ).

Decision taken by the coordinator (OODA-275), stated for override: R39 counts every landing. Its purpose is "main
moved since the red run"; which completion path a landed merge took does not change what main holds.

## Part A: both R39 readers read the landed predicate

1. Red first: write `tests/test_sel141_r39_counts_every_landing.py` with, at least: `merged_after` true when the only
   finish after the red run is `return_unfiled` and when it is `parts_not_in_merge`; false when the only later finish
   is `merge_blocked` or `session_failed`; `_merged_on_full_pass` true for a `return_unfiled` and a
   `parts_not_in_merge` finish whose `merge.gate_evidence` is a passing full gate, and false for either on a scoped
   or failing gate; `scheduled_due` returns `main_red_merged` after a red run followed by a `return_unfiled` finish.
   Run it on the base and record which fail in the RESULT.
2. Change `merged_after` and `_merged_on_full_pass` to use `stations.finish_landed` (import it; do not copy the
   tuple). Read every other `outcome == "merged"` / `"merged"` literal in `gate_plan.py` and state for each whether it
   is R39's and was changed, or another rule's and was left, with the reason.
3. Record the amendment as `docs/design/AD-034_ADDENDUM_28_r39_counts_every_landing_on_main.md` (if 28 is taken by then, the next free number, said in the RESULT) citing SEL-135 and this
   task, and stating that R39's "merged" means "landed" (`finish_landed`).
4. Run SEL-041, SEL-062 and the gate-plan tests and the new file; then the full suite, detached, polled to its EXIT
   line. Write the RESULT with counts.

**Not this task:** `qc.py` and `optimistic.reading`'s merged-vs-blocked baseline (AD-037-R9, a fixed population
SEL-135 left on purpose), `completion_gate.MERGED_FINISH_OUTCOMES`, or any sweep.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel141_r39_counts_every_landing.py tests/test_sel041_gate_plan.py tests/test_sel062_part_a.py tests/test_sel062_part_b.py tests/test_sel062_part_c.py -q -p no:cacheprovider` passes.
