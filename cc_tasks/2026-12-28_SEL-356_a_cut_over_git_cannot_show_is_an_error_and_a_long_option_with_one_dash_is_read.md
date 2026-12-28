# SEL-356: a cut-over commit git cannot show is an error, and a shell's long option with one dash is read

**Status:** proposed
**Author:** REVIEW-025 (a dispatched session that did not write the reviewed code), 2026-12-28, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989
**Found in:** seldon:docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/review.md#F-04
**Failure class:** none (no class holds session_guard; seldon/core/events.py returned only a candidate group) | seen before: first | cause: an unreadable commit is read as one that did not cut over, and bash's long options are looked for with two dashes only (record: docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml F-04, F-06) | change: removes the cause | sfv: unclassed
**Governing:** AD-040-R3 and R5 (the store under git's common directory; the cut-over), AD-038-R44 as amended by ADDENDA 33 and 35 (the signal guard).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975), as AD-038 ADDENDUM 33 cites it. No departure.
**Spend:** est. 250k tokens. Basis: two small findings with their red tests written, against SEL-331's 350k for four.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/events.py, seldon/core/controls.py, docs/evidence/guard_signals/sel356.md, tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py, docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. The line
numbers are those of 2026-12-28; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: two readings that take something else for an answer

Move the tests of F-04 and F-06 from `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/red_tests_queued.py` into
`tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py`, run them red, then fix.

1. F-04 (`events.cut_over_commit`): when `git show` cannot read the commit that carries the cut-over's subject, the commit is taken
   for one that set no placement. `_history_elsewhere` then says the store has no lines elsewhere, and a new empty store may be made. Its
   own docstring says an unknown answer raises. Raise `EventStoreConfigError` for the commit itself, unless the commit is readable and
   only holds no `seldon.yaml`. A parent that is absent (a root commit, a shallow clone) needs its own answer: say which, and test it.
2. F-06 (`controls._first_operand`, and the search for `-c` in `_signal_reach`): this machine's bash and sh take a long option with one
   dash too (`-rcfile FILE`, `-init-file FILE`, `-norc`), tried with `echo` as the script. The guard reads such a word as letters, so the
   `c` in `-rcfile` is taken for `-c` and a signal behind it goes through. Read bash's long names with one dash or two before reading a
   word as letters. Try each shell with `echo` as the script and zsh with `-f`; never trace a shell (`-x`), which prints the startup
   files. Test what must stay allowed: the same forms with a harmless script, and with a script file after the value. Replay the guard over
   the recorded commands as `docs/evidence/guard_signals/sel341.md` did, write `sel356.md` beside it, and say in the RESULT which
   verdicts changed. Add no other spelling: AD-038 ADDENDUM 35 states that such a list is never complete.
3. Run the tests the changes touch.
4. Set the rows of F-04 and F-06 in `docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml` to `disposition: fixed` with the new `test:` (or
   `rejected` or `wont_fix` with `evidence:`), keep `task:`, remove the moved tests from `red_tests_queued.py` (and the file when it
   is empty; the other follow-up holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-28_REVIEW-025_review_1464_changed_lines_of_seldon_code_merged_since_03a7a989/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel356_two_readings_that_took_an_error_or_a_dash_for_an_answer.py -q -p no:cacheprovider` passes.

**This task may not:** run any command the guard's tests hold (each is text handed to the gate), run a cut-over on a real project, refuse a `kill` of a session's own pid or group, or edit a file in another repository.
