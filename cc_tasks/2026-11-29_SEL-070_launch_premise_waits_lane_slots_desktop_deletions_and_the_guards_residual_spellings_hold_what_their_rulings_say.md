# SEL-070: launch-premise waits, lane slots, Desktop deletions and the guard's residual spellings hold what their rulings say

**Status:** proposed
**Author:** REVIEW-002 (a dispatched session that did not write the reviewed code), 2026-11-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0
**Found in:** seldon:docs/reviews/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0/review.md#F-01
**Governing:** AD-038-R47 (launch premises wait), AD-038-R40 as amended by ADDENDUM 17 (the coordination lane), DESK-001 and SEL-066's deletion rule (AD-038-R48/R49), AD-038-R44 (the session guard, "ordinary reach") and PL-018, AD-034-R26 and R41 as amended by ADDENDUM 15.
**Prior art:** named per finding in the review record. Airflow sensors in `mode="reschedule"` fail at their `timeout` (F-02); complete mediation, Saltzer and Schroeder 1975, as an OS-enforced read deny (F-04); idempotent alerting, one Issue per episode, as `_premise_wait` already does (F-03).
**Spend:** est. 900k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/desktop_commit.py, seldon/core/stations.py, seldon/commands/dispatch.py, seldon/commands/dispatch_stations.py, seldon/core/dispatch.py, seldon/core/controls.py, seldon/core/completion_gate.py, seldon/commands/dispatch_gate.py, seldon/commands/dispatch_worktree.py, seldon.yaml, docs/design/, tests/
**Parts:** A 0.5, B 0.5.

REVIEW-002 found these in the code merged between 078b80d0 and fe88fb5c (`**Found in:**` names the first; this task remediates F-01 to F-11, each an Issue). None is of a class the review could fix itself: nothing here destroys bytes git does not keep, spends money without bound, or takes the operator's authority. Each fix names its finding's Issue and carries a test that fails first. A finding whose correct fix is a new decision records that decision (an AD amendment) rather than patching around it.

## Part A: the dispatcher's stations and the lane (F-02, F-03, F-05, F-06, F-07, F-10)

- F-03: an `at: launch` premise whose check is unrunnable is released by c13 next pass (`is_wait_premise` compares only the statement, `seldon/core/stations.py:1636`), refused again by station (a), and a fresh `factual_error` Issue is filed every pass (`seldon/commands/dispatch.py:2784`, no dedup). Compare the recorded outcome too, and file one Issue per premise episode.
- F-02: a launch-premise wait has no timeout and no alarm (`seldon/core/stations.py:1590-1593`); the prior art it cites fails at a timeout. Add a configured limit (or a stuck-streak criterion) and record the choice in AD-038.
- F-05: lane candidates all share one `lane_decl`, so two lane tasks always overlap and `coordination_lane.slots > 1` never acts (`seldon/core/dispatch.py:668-678`). Decide whether lane tasks may run beside each other; either honour `slots` or refuse `slots > 1` at load.
- F-06: a leftover `.seldon/gate_main` without the ownership marker stops the scheduled gate on every pass with stderr only (`seldon/commands/dispatch_gate.py:199-201`); record it as an event the stuck streak reads.
- F-07: R41 holds a task a person blocked that was never launched (`seldon/core/completion_gate.py:58`, `return blocked_at > launched_at` with no launch at -1); decide whether R41 reads only dispatcher-made blocks.
- F-10: `gate_evidence` treats every stop-gate check as evidence except a presence test of the task's own RESULT (`seldon/commands/dispatch_worktree.py:1000-1018`); `true` or `ls` passes. Invert the default or declare evidential patterns in config.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel070 and part_a"` passes.

## Part B: Desktop deletions, the guard and the merge's record (F-01, F-04, F-08, F-09, F-11)

- F-01: `commit_governed` now commits a deletion of any tracked file under the Desktop roots (a gated AD note, a registered task file, a RESULT) with no judge, and the pre-commit hook reads only `--diff-filter=ACM` (`seldon/core/desktop_commit.py:517-528`, `seldon/core/hooks.py:673-674`). Admit deletions only for declared paths (factory's `for_operator/` move) and refuse a registered artifact's `source_file`.
- F-04: the session guard still passes `grep -r` and `find` from a parent and a shell glob over the secrets directory (`seldon/core/controls.py:204-237`; probe in the review), and the planted controls try only the spellings the guard was written for (`PLANTED_SPELLINGS`, `:80`). Report the known gaps as controls, and make PL-018 (an OS-enforced deny) a dated task or mark the parser `# KLUDGE:` with it.
- F-08: the dispatcher's `by: merge` completion records no gate evidence on the task and does not refuse `evidence is None` (`seldon/core/completion_gate.py:164-165`).
- F-09: `launch_andon_stops` trusts andon events read from the branch's own store (`seldon/commands/dispatch_worktree.py:964`); a session can only stop its own merge, so bound it by actor and time or retire it with a dated marker.
- F-11: the new tests prove the patched spellings and paths only; add the tests the review lists (lane `slots: 2`, an unrunnable launch premise over three passes, refused deletions of a task file and an AD note).

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel070 and part_b"` passes.
- `check: test -f cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say_RESULT.md` passes.

**This task may not:** touch another repository.
