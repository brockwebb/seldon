# SEL-327: the signal guard reads three more spellings, one of them its own start line

**Status:** proposed
**Author:** REVIEW-022 (a dispatched session that did not write the reviewed code), 2026-12-26, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802
**Found in:** seldon:docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/review.md#F-03
**Failure class:** none (no class holds session_guard; seldon/core/controls.py returned only a candidate group) | seen before: first | cause: the guard takes the word after -c for the script though it can be the end-of-options mark, reads a value option only when it is written alone, and does not read what the start line it recommends runs (record: docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml F-03) | change: removes the cause | sfv: unclassed
**Governing:** AD-038-R44 as amended by ADDENDUM 33 (Amendment 33.1), and ADDENDUM 35 (what the guard reads and what it states it misses).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975), as ADDENDUM 33 cites it; POSIX Utility Syntax Guidelines 5 and 10 (clustered options, `--`), from memory, requires verification. No departure.
**Spend:** est. 250k tokens. Basis: one finding of three spellings with its red tests written, against SEL-317's 300k for two findings in the same function.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/test_sel327_the_signal_guard_reads_its_own_start_line.py, docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml` (F-03), `red_tests_queued.py` beside it, `reviewer.md` (L3-1), and AD-038 ADDENDUM 35 section 4.
The line numbers are those of 2026-12-26; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: a signal behind these three spellings is refused

Move the tests named below from `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/red_tests_queued.py` into `tests/test_sel327_the_signal_guard_reads_its_own_start_line.py`, run them red, then fix.

1. F-03 (`_signal_reach`, `_unwrapped`), each a form the guard already reads when it is written another way:
   - `bash -c -- 'pkill x'`: the word after `-c` can be `--`, and the script is the one after it.
   - `sudo -nu root pkill x`: a value option at the end of a cluster takes the next word, as `-u root` does alone.
   - `perl -MPOSIX -e 'setsid; exec @ARGV' sh -c 'pkill x'`: the start line `_signal_reason` tells a session to use. What
     follows it is a command and is read as one. Only this start line, held in one constant the message also uses; any
     other interpreter string stays the stated limit it is.
2. Write the tests of what must stay allowed: the start line with a harmless command, and with a `pkill` held to the session.
3. Replay the guard over the recorded commands as `docs/evidence/guard_signals/sel317.md` did, and say in the RESULT which verdicts
   changed. A command that was allowed and did no harm must not be refused.
4. Do not add other spellings. ADDENDUM 35 states that such a list is never complete.
5. Run the tests the changes touch.
6. Set the row of F-03 in `docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml` to `disposition: fixed` with their new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep their `task:`, remove their tests from `red_tests_queued.py` (and the file when it
   is empty; SEL-326 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-26_REVIEW-022_review_1137_changed_lines_of_seldon_code_merged_since_a3a0f802/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel327_the_signal_guard_reads_its_own_start_line.py -q -p no:cacheprovider` passes.

**This task may not:** run any command the guard's tests hold (each is text handed to the gate), refuse a `kill` of a session's own pid or group, or edit a file in another repository.
