# SEL-332: the signal guard finds the script after any option, and the command after its start line

**Status:** proposed
**Author:** REVIEW-023 (a dispatched session that did not write the reviewed code), 2026-12-27, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504
**Found in:** seldon:docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/review.md#F-02
**Failure class:** none (no class holds session_guard; seldon/core/controls.py returned only a candidate group) | seen before: first | cause: the guard takes the word after -c, or after one -- behind it, for the script, where a shell reads its options to their end first (record: docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml F-02) | change: removes the cause | sfv: unclassed
**Governing:** AD-038-R44 as amended by ADDENDUM 33 (Amendment 33.1), and ADDENDUM 35 (what the guard reads and what it states it misses).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975), as ADDENDUM 33 cites it; POSIX `sh` (options, then the command string) and Utility Syntax Guideline 10 (`--`), from memory, requires verification. No departure.
**Spend:** est. 250k tokens. Basis: one finding with its red tests written, the shape and estimate of SEL-327.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/test_sel332_the_signal_guard_reads_past_options.py, docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml` (F-02), `red_tests_queued.py` beside it, and `reviewer.md` (L3-1). The line numbers
are those of 2026-12-27; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: a signal behind an option at these two places is refused

Move the tests named below from `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/red_tests_queued.py` into `tests/test_sel332_the_signal_guard_reads_past_options.py`, run them red, then fix.

1. F-02 (`_signal_reach`, `_unwrapped`):
   - After `-c` a shell reads the rest of its options, then takes the first operand as the script. Skip each option word,
     with the value of one that takes a value (`-o`, `-O`, also at the end of a cluster), and one `--`. One reading of a
     shell's options, not one more spelling: `_reads_its_script` reads the same words and should share it.
   - After the start line, `perl` drops one `--`. Skip it.
2. Write the tests of what must stay allowed: the same forms with a harmless script, with a `pkill` held to the session, and a
   script whose later arguments start with `-`.
3. Replay the guard over the recorded commands as `docs/evidence/guard_signals/sel317.md` did, and say in the RESULT which
   verdicts changed. A command that was allowed and did no harm must not be refused.
4. Add no other spelling. ADDENDUM 35 states that such a list is never complete.
5. Run the tests the changes touch.
6. Set the row of F-02 in `docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml` to `disposition: fixed` with the new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep `task:`, remove the moved tests from `red_tests_queued.py` (and the file when it is
   empty; SEL-331 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel332_the_signal_guard_reads_past_options.py -q -p no:cacheprovider` passes.

**This task may not:** run any command the guard's tests hold (each is text handed to the gate), refuse a `kill` of a session's own pid or group, or edit a file in another repository.
