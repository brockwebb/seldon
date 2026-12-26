# SEL-317: the signal guard reads a changed scratch variable, and the spellings it misses

**Status:** proposed
**Author:** REVIEW-021 (a dispatched session that did not write the reviewed code), 2026-12-26, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4
**Found in:** seldon:docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/review.md#F-04
**Failure class:** none (no class holds session_guard; seldon/core/controls.py returned only a candidate group) | seen before: first | cause: the guard fills `reset` only from assignments and export-style builtins, and reads a shell's script only after -c, a here-document or eval (record: docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml F-04 and F-05) | change: removes the cause | sfv: unclassed
**Governing:** AD-038-R44 as amended by ADDENDUM 33 (Amendment 33.1), AD-038-R45 (Amendment 33.2).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975), as ADDENDUM 33 cites it; the bash manual for the builtins that set a variable, already read for `_ASSIGNING_BUILTINS` (SEL-120). No departure.
**Spend:** est. 300k tokens. Basis: two findings in one function with their red tests written, against SEL-303's 600k for five.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py, docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml` (F-04 and F-05), `red_tests_queued.py` beside it, and `reviewer.md` (L3-1, L3-2, L4-3). The line numbers
are those of 2026-12-26; read each live line again before changing it. Follow the fixing-a-fault skill.

## Part A: a signal the line spells out is read

Move the tests named below from `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/red_tests_queued.py` into `tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py`, run them red, then fix.

1. F-04 (`_signal_reach`, `_pattern_is_own`): after `unset TMPDIR`, `read TMPDIR` or `printf -v TMPDIR ''`, the guard still
   puts the launch's folder in place of `$TMPDIR`, so `pkill -f "$TMPDIR/"` goes through and matches almost every process
   this user runs. Add the operands of `unset` and of the builtins in `_ASSIGNING_BUILTINS` to `reset` (`printf` only
   with `-v`). Plant one `unset` case in `_SIGNAL_PLANTS`.
2. F-05: ten spellings whose signal is written out on the line go through. Read each where the reader already has a
   place for it: the wrappers' long options that take a value, `noglob`, `repeat N`, `function NAME`, a shell's
   here-string, `env -S`, `find -exec` and its like, a substitution inside zsh's parameter flags. A program piped into a
   shell (`echo "pkill x" | bash`) may be read or stated as a gap. Where reading one would need a second parser, state
   it as a limit instead of reading it, and mark that finding's row so.
3. Replay the recorded calls (`docs/evidence/guard_signals/replay.py`) before and after: no call that went through and
   signalled only its own processes is refused now. Say both counts in the RESULT.
4. Write the limits that are left into the design record as an addendum to AD-038 ADDENDUM 33 section 5.
5. No test may start a `pkill`, `killall` or `kill`: each is text handed to the gate, as now. Run the tests the change touches.
6. Set the rows of F-04 and F-05 in `docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml` to `disposition: fixed` with their new `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep their `task:`, remove their tests from `red_tests_queued.py` (and the file when it
   is empty; SEL-318 holds the others), and re-run
   `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py -q -p no:cacheprovider` passes.

**This task may not:** run any of the commands it tests, admit a call the guard refuses now, or edit a file in another repository.
