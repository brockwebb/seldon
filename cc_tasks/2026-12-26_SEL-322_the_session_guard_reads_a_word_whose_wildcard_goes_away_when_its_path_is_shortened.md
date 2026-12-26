# SEL-322: the session guard reads a word whose wildcard goes away when its path is shortened

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-26. **Authored by:** factory OODA-601 (the coordinator's check-in), which met the fault twice in its own session.
**After:** 2026-12-26_SEL-317_the_signal_guard_reads_a_changed_scratch_variable_and_the_spellings_it_misses
**Governing:** AD-038-R44 as amended by ADDENDA 17, 20 and 33 (the session guard); SEL-291 (a gate that fails refuses the call).
**Prior art:** fail-safe defaults (Saltzer and Schroeder 1975), as ADDENDUM 33 cites it. Internal: `_glob_root`, a few lines below in the same file, already gives its `min` something to fall back on. No departure.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.15M tokens. A reading, not a stop. Basis: judgment: one line of one function with its cause reproduced, and one test file; SEL-317 is estimated at 0.3M for two findings there.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/test_a_wildcard_the_path_drops_is_read.py
**Failure class:** none (no class holds session_guard; seldon/core/controls.py returned only a candidate group) | seen before: first | cause: `_command_reach` tests the word for a wildcard before `os.path.normpath` and looks for its position after it, and a `..` after the wildcard's own part of the path removes it, so `min` gets nothing (record: seldon/core/controls.py:807) | change: removes the cause | sfv: none (a deterministic parser; no state of the pipeline)
**Parts:** A 1.0
**Premises:**
- premise: the line is still as it was read | check: grep -q "cut = min(i for i, ch in enumerate(absolute) if ch in _SHELL_GLOB_CHARS)" seldon/core/controls.py | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. A file outside Touches that the work needs is named in the RESULT.

## Why

A Bash call is refused with `GUARD: the session guard failed on this call (ValueError: min() iterable argument is empty)` when one of its words holds `*`, `?` or `[` in a part of a path that a later `..` removes. Calling `_command_reach` directly
on 2026-12-26 gave that error for `cat a[1]/../b` and for `ls d*/../x`; `ls d*/y` was read as it should be. An inline Python script with a word like `x['K']+'/../y'` meets it too, which is how a read-only command of OODA-601 was refused. Over the four days before,
the error text was in 2 session transcripts (3 lines), so it is rare. It costs a session a retry, and nothing gets through: the gate refuses when it fails (SEL-291).

## Part A

1. Red tests first, in `tests/test_a_wildcard_the_path_drops_is_read.py`, calling the guard's functions with text only: the three words above raise nothing.
2. Fix it without opening a hole. **Do not simply skip the word.** The shell does expand `d*/../x`, so a word of that kind can still reach a guarded folder. When shortening removes the wildcard, judge the shortened path as a plain path, with the same
   parent rule the function uses for a recursive program. Test it: a word whose shortened path is a guarded folder, or lies inside one, is refused with the guard's own words and not as a failure of the gate.
3. A wildcard before the `..` can expand to a symbolic link, and then the shell's path is not the shortened one. Say in a comment whether that is read or is a known gap, in the way the file already lists its gaps.
4. Look for the same shape in the rest of the file (a test made before a path is changed and used after it), and correct one only if a red test shows it.
5. Run the test files that call the guard, `tests/test_sel073_part_a.py` among them.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_wildcard_the_path_drops_is_read.py -q -p no:cacheprovider` passes.

**This task may not:** let through a call the guard refuses now for a guarded path, or edit a file in another repository.
