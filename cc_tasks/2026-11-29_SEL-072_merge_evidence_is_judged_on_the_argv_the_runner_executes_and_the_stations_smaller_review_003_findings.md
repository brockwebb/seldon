# SEL-072: merge evidence is judged on the argv the runner executes, and the stations' smaller REVIEW-003 findings

**Status:** proposed
**Author:** REVIEW-003 (a dispatched session that did not write the reviewed code), 2026-11-29, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c
**Found in:** seldon:docs/reviews/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c/review.md#F-01
**Governing:** AD-034-R26 (nothing merges without evidence that could have failed) as amended by ADDENDUM 17, AD-034-R41, AD-037-R9 and R25, AD-038-R40 as amended by ADDENDUM 20.
**Prior art:** named per finding in the review record. Mutation testing (DeMillo, Lipton and Sayward 1978): a check that passes on a planted-red tree is not evidence (F-01); the check runner's own argv, not a shell model, is what is classified (POSIX exec semantics, F-01).
**Spend:** est. 700k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/commands/dispatch_worktree.py, seldon/commands/dispatch.py, seldon/core/stations.py, seldon/core/completion_gate.py, seldon.yaml, tests/
**Parts:** A 0.6, B 0.4.

REVIEW-003 found these in the code merged between fe88fb5c and 3b2d2be1 (`**Found in:**` names the first; this task remediates F-01, F-02, F-09, F-11, F-12, F-14, F-15, F-20 and F-21, each an Issue). None is of a class the review could fix itself. Each fix names its finding's Issue and carries a test that fails first.

## Part A: what counts as merge evidence (F-01, F-02)

- F-01: `evidential_check` (`seldon/commands/dispatch_worktree.py:1029`) parses a check as a shell list, but `stations.check_argv` (`seldon/core/stations.py:681`) runs it as argv with no shell: `true && pytest tests/` runs `/usr/bin/true` and counts. The declared `dispatch.evidential_checks` patterns are `re.search` over the raw text, so `grep -q pytest <RESULT>` and `seldon gate plan` count. Classify the argv `check_argv` will execute (program and subcommand), and add a test that runs each classified command through `run_check` on a tree where the test fails.
- F-02: `_gate_reading` (`seldon/commands/dispatch.py:1936`) counts a check as evidential without reading its outcome; an `unrunnable` check never blocks the Stop gate, so it must not count. Count only checks whose outcome is `pass`.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel072 and part_a"` passes.

## Part B: the stations and the completion record (F-09, F-11, F-12, F-14, F-15, F-20, F-21)

- F-09: assert the merge's R26 evidence before the fast-forward, so `merge_completion`'s refusal (`dispatch_worktree.py:1920`) can never fire after code is on main.
- F-11: the KLUDGE at `dispatch_worktree.py:1001` reached its teardown date; remove the branch-store stop read, or record why it stays with a new date and a task.
- F-12 and F-15: `merge_completion` (`seldon/core/completion_gate.py:178-184`) accepts any truthy source and records one of four id kinds under `completion_gate`; validate the source against the `gate_evidence` vocabulary, record the id's kind, and carry the `stop_gate` event id.
- F-14: `stations_live()["worktree"]` (`seldon/core/stations.py:1910`) is a binding identity test; read liveness from a recorded supervisor inspection instead, or say in `dispatch status` when none is on record.
- F-20: a launch premise that times out once becomes `unrunnable` (`stations.py:1597`); escalate only after a configured number of consecutive timeouts in one episode, and wait before that.
- F-21: `_parse_ts` is defined twice in `stations.py` (953, 1571); the second shadows the first for every caller. Keep one, with one contract, and make callers that subtract its result handle a bad value.

Acceptance:
- `check: python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel072 and part_b"` passes.

**This task may not:** change AD-038-R40's lane overlap rule (REVIEW-003 F-19 declined it), or touch another repository.
