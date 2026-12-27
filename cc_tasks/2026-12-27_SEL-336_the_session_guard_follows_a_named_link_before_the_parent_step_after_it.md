# SEL-336: the session guard follows a named link before the `..` after it, when the word also holds a wildcard

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-27. **Authored by:** factory OODA-617 (the coordinator's check-in), from SEL-322's RESULT, "What still goes through", third item.
**Governing:** AD-038-R44 as amended by ADDENDA 17, 20 and 33 (the session guard).
**Prior art:** POSIX.1-2017 XBD section 4.13, pathname resolution: a symbolic link before a `..` is followed first, so `..` is the parent of the link's target (cited from memory; the task has no network). Fail-safe defaults (Saltzer and Schroeder 1975), as ADDENDUM 33 cites it. Internal: `_resolve` in the same file already resolves a word with no wildcard this way. No departure.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.2M tokens. A reading, not a stop. Basis: judgment: one function, its cause reproduced, and one test file; SEL-322, two faults in the same function, was estimated at 0.15M.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/test_a_named_link_before_a_parent_step_is_followed.py, docs/evidence/guard_named_link/**
**Failure class:** none (no class holds session_guard; seldon/core/controls.py returned only a candidate group) | seen before: first | cause: `_command_reach` shortens a word that holds a wildcard with `os.path.normpath`, which removes a link and the `..` after it as text, before the literal part is resolved, so the guard judges another folder than the one the shell opens (record: seldon/core/controls.py:882) | change: removes the cause | sfv: none (a deterministic parser; no state of the pipeline)
**Parts:** A 1.0
**Premises:**
- premise: the word is still shortened as text before its links are followed | check: grep -q "absolute = os.path.normpath(expanded if os.path.isabs(expanded)" seldon/core/controls.py | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill. A file outside Touches that the work needs is named in the RESULT.

## Why

With `other/dlink` a link to `vault/dir`, and `vault/secrets` guarded, `cat dlink/../secr*/x` run in `other` prints the guarded file and the guard lets it through. OODA-617 ran `docs/evidence/guard_wildcard/gap.py` on 2026-12-27 and saw it.
The same word without the wildcard, `cat dlink/../secrets/x`, is refused. The link's name stands in the word, so the guard can read it. No session is known to have done this; it is a gap found by reading.

## Part A

1. Red tests first, in `tests/test_a_named_link_before_a_parent_step_is_followed.py`, on a planted folder under the test's own temporary directory, calling the guard's functions with text only: the word above is refused in the guard's own words, as a relative and as an absolute path.
2. Fix it: the part of the word before its first wildcard is resolved with its links followed, before any `..` in it is dropped. What follows the first wildcard is read as it is now.
3. A wildcard that itself expands to a link before a `..` (`cat d*/../secrets/x`, `cat d*/../secr*/x`) stays the known gap the code's comment states. Do not expand wildcards on disk for it. Keep the comment true.
4. Compare the old guard with the new one on the recorded calls and on random words, as `docs/evidence/guard_wildcard/compare.py` does. Run no command in it. Put the script and its output in `docs/evidence/guard_named_link/`. Name every call whose answer changed, and say for each kind whether the new answer is the right one.
   Make the comparison finish in about a minute, or run its parts side by side. If a sample is used, say its size.
5. Run the test files that call the guard, `tests/test_sel073_part_a.py` and `tests/test_a_wildcard_the_path_drops_is_read.py` among them.

**Prediction:** no recorded call goes from refused to through, and the words of step 1 go from through to refused. A call refused before for a guarded path that goes through now, where the shell would reach that path, refutes the change.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_a_named_link_before_a_parent_step_is_followed.py tests/test_a_wildcard_the_path_drops_is_read.py -q -p no:cacheprovider` passes.

**This task may not:** let through a call that reaches a guarded path and is refused now, or edit a file in another repository.
