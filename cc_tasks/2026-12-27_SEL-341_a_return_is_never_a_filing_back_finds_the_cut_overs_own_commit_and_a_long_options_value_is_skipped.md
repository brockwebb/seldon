# SEL-341: a return is never a filing, --back finds the cut-over's own commit, and a long option's value is skipped

**Status:** proposed
**Author:** REVIEW-024 (a dispatched session that did not write the reviewed code), 2026-12-27, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147
**Found in:** seldon:docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/review.md#F-02
**Failure class:** none (no class holds filing_unaddressed or session_guard; seldon/core/event_ref.py returned only a candidate group) | seen before: first | cause: Kind is not a header the return's writer owns; the cut-over's commit is found by a phrase any later message may quote; a long option is taken to have no value (record: docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml F-02, F-04, F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-036-R16 as amended by ADDENDUM 35 (the Stop gate judges the return), AD-036-R17 (what a filing is), AD-040-R5 and section 8 (the cut-over and its reversal), AD-038-R44 as amended by ADDENDA 33 and 35 (the signal guard).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975), as AD-038 ADDENDUM 33 cites it. No departure.
**Spend:** est. 300k tokens. Basis: three small findings with their red tests written, against SEL-331's 350k for four.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/returns.py, seldon/core/event_ref.py, seldon/core/controls.py, docs/conventions/dispatched_session_protocol.md, tests/test_sel341_three_places_a_reading_stops_short.py, docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml`, `red_tests_queued.py` beside it, and `reviewer.md`. The line numbers are those of
2026-12-27; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: three readings that stop short of what they must read

Move the tests named below from `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/red_tests_queued.py` into `tests/test_sel341_three_places_a_reading_stops_short.py`, run them red, then fix.

1. F-02 (`returns.OWNED_HEADERS`): a return is a task, so its writer owns `Kind`, and a section that sets it is refused.
   Name it in the line of headers a section may not set in `docs/conventions/dispatched_session_protocol.md`. Check that no
   return already filed set it.
2. F-04 (`event_ref._back_ignored`): take the commit that made the cut-over, not one that quotes it. Match the subject line,
   and check the commit's effect (it set the placement to `common_dir`). Read `events._history_elsewhere`, which runs the
   same search and asks only whether any commit matches; change it only if a quote can mislead it to a wrong answer. SEL-331's
   and SEL-323's tests stay green unedited.
3. F-05 (`controls._first_operand`): a long option that takes a value takes the next word: bash's `--rcfile` and
   `--init-file`, zsh's `--emulate`. Try each shell with `echo` as the script, and zsh with `-f`; never trace a
   shell (`-x`), which prints the startup files. Write the tests of what must stay allowed: the same forms with a harmless
   script, and with a script file after the value. Replay the guard over the recorded commands as
   `docs/evidence/guard_signals/sel332.md` did, and say in the RESULT which verdicts changed. Add no other spelling: AD-038 ADDENDUM 35
   states that such a list is never complete.
4. Run the tests the changes touch.
5. Set the rows of F-02, F-04 and F-05 in `docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml` to
   `disposition: fixed` with the new `test:` (or `rejected` or `wont_fix` with `evidence:`), keep `task:`, remove the moved
   tests from `red_tests_queued.py` (and the file when it is empty; SEL-340 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-27_REVIEW-024_review_653_changed_lines_of_seldon_code_merged_since_63b6a147/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel341_three_places_a_reading_stops_short.py -q -p no:cacheprovider` passes.

**This task may not:** run any command the guard's tests hold (each is text handed to the gate), run a cut-over on a real project, refuse a `kill` of a session's own pid or group, or edit a file in another repository.
