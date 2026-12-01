# SEL-080: the session guard refuses again the paths SEL-073 let through, a file tool's `$` path and a `pushd` it did not follow

**Status:** proposed
**Author:** REVIEW-005 (a dispatched session that did not write the reviewed code), 2026-12-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88
**Found in:** seldon:docs/reviews/2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88/review.md#F-01
**Governing:** AD-038-R44 as amended by ADDENDUM 17 and ADDENDUM 20 (the session guard and its known gaps, R45), SEL-073 (REVIEW-003 F-04, F-10).
**Prior art:** POSIX `pushd`/`popd`/`cd -` semantics (bash manual, "Directory Stack Builtins"); Saltzer and Schroeder 1975, complete mediation, as the guard's module already cites it (PL-018 stays the root-cause fix; this task only restores what the parser read before SEL-073).
**Spend:** est. 400k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/
**Parts:** A 1.

REVIEW-005 found two regressions in SEL-073's change to the session guard (`seldon/core/controls.py`). Each was confirmed by running `controls.refusal` on this code and on the code at `2869fb88` (REVIEW-005's `review.md`, Verification): before SEL-073 each spelling was refused; after it, none is. Neither is planted in the controls (`PLANTED_SPELLINGS`, `KNOWN_GAP_SPELLINGS`) or tested, so `limits_tried` reports `ok` over them. This task remediates F-01 and F-02, each an Issue, each with a test that fails first.

## Part A: the guard reads a file tool's literal path and the directory stack it follows

- F-01: `_expand` (`seldon/core/controls.py:191`) returns None for any value holding a `$`, and `refusal` resolves a file tool's `_PATH_KEYS` value through it (`_resolve`), so `Read file_path=<root>/cc_tasks/$x.md` and `Edit file_path=<root>/cc_tasks/$/../x.md` are not refused. SEL-073's reason (F-10: a shell variable's value is the session shell's, not the hook's) is about Bash words; a file tool does no shell expansion, so its `$` is a literal character. Resolve a file tool's path argument literally (`~` expanded, no `$` rule) and keep `_expand`'s rule for Bash words only. Test: Read, Edit, Write and Grep `path` values holding `$` under a guarded root are refused.
- F-02: `simple_commands` follows `pushd`'s operand (`_CD_PROGRAMS`, `seldon/core/controls.py:223`, `:247`, `:261`) but not `pushd -n` (no directory change), `popd` or `pushd +N`/`-N` (stack rotations), so `pushd -n /tmp && cat cc_tasks/x.md`, `pushd /tmp && popd && cat cc_tasks/x.md` and `pushd /tmp && pushd +1 && cat cc_tasks/x.md` are not refused; before SEL-073 all three were. `cd -` was missed before and after (it is listed so the fix covers it). A word the parser cannot follow must not leave `here` at a directory the shell is not in: `pushd -n` leaves `here` unchanged; `popd`, `pushd ±N` and `cd -` make it unknown, so later relative words are read against every directory the line could be in (the starting one and those it pushed) or refused, never against the last pushed one alone. Plant the four spellings in `PLANTED_SPELLINGS` (or, for any the fix does not close, in `KNOWN_GAP_SPELLINGS` with its plant) so `limits_tried` tries them.

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel080"` passes.

**This task may not:** extend the guard's parser beyond restoring these spellings (PL-018 is the root-cause fix), or touch another repository.
