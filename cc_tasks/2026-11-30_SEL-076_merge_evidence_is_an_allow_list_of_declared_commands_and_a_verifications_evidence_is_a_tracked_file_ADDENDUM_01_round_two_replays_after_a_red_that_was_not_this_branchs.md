# SEL-076 ADDENDUM 01: round two replays the kept branch after a merge red that was not this branch's

**From:** factory coordinator, Desktop thread FCT-11, 2026-11-30 14:55 EST.

Round one finished its work and was blocked at the merge. The gate log
(`logs/dispatch/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.gate.log`)
ends `1 failed, 4331 passed, 8 skipped`: `tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`
timed out with both of its tasks `completed`.

A read-only diagnosis (SEL-079 ADDENDUM 01) found that this branch's diff touches nothing between the fast-forward
and the lease release, that the test file is unchanged by it, and that the test's stubs never append to the event
store. The red is not this branch's. Its cause is SEL-079's to find. This is the first red (F-027 item 2 parks a task
at the second).

**Round two:** replay the kept branch onto main as SEL-074's ADDENDUM 02 did (reset to the round-one branch, rebase
onto main, which now carries SEL-078's store lock, AD-034-R43). Redo neither Part. If the rebase conflicts with
SEL-078's change, resolve it, rerun this task's own tests, and say what conflicted in the RESULT. If the merge gate is
red again on the same test, do nothing further: it is parked until SEL-079 lands.
