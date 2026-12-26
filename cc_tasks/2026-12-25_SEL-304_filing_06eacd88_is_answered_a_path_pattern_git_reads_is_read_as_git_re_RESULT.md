# RESULT: SEL-304, a bracket in a path pattern is read as git reads it, or refused

**Done: Part A.** Seldon's path matcher now gives git's answer for every bracket pattern it accepts, over 4,209 generated patterns. Two bracket forms that
would protect nothing are refused when the configuration loads. No repository's patterns change what they match.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-304_filing_06eacd88_is_answered_a_path_pattern_git_reads_is_read_as_git_re.md`. No addendum.
**Failure class:** none (no class holds seldon/core/wildmatch.py) | seen before: first | cause: `_class` ended a bracket expression at the first `]` and doubled every backslash (record: seldon/core/wildmatch.py `_class` at `b1fcf7c1`) | change: removes the cause | sfv: none (a deterministic reader applied a wrong rule)

Recall used: seldon:AD-038-R49, seldon:2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_are_answered_RESULT

## The comparison with git

`git check-ignore` was the reference, with 129 one-character paths per pattern (`docs/evidence/wildmatch_brackets/compare.md`, 27 s a run).

| | Before | After |
|---|---|---|
| Accepted patterns that disagree with git on some path | 1,940 | 0 |
| Patterns refused though git matches something | 478 | 2 |

The two still refused are deliberate: both hold a letter outside ASCII inside brackets.

## What changed

- **Read as git reads it:** the twelve POSIX classes, an escape inside brackets, a leading `-`, and a backward range (`[f-a]` holds only `f`).
- **Refused, with the pattern and the form named:** an unknown class such as `[[:nope:]]`, and a letter outside ASCII inside brackets (`[é]`). Git takes one byte
  of that letter, so it never matches the letter.
- **Also changed, outside brackets:** names are now compared as bytes, as git does. `?.md` no longer matches `é.md`, which takes `??.md`. `*`, `**` and a letter
  written as itself are unaffected. Brackets could not agree with git without this.

The refusal is in `compile_pattern`, so the `desktop_commit` lists get it as well as `dispatch.protected_paths`. The fifth row of the task's table
(`a[[:nope:]]b`) is therefore tested as a refusal, not as a non-match.

## Every repository's patterns

The loaders ran over all 23 directories with a `seldon.yaml`, which include every registered repository. Every list loads. Only factory declares patterns, five of
them, and each matches the same tracked files as before (`docs/evidence/wildmatch_brackets/consumers.md`).

## Tests

- 23 of the new cases failed before the change (`docs/evidence/wildmatch_brackets/red.txt`).
- All 19 test files that name the matcher, protected paths or governed commits pass: 362 tests, after the commit.

No dependency was added, and no file outside Touches was changed.

## For factory

**Nothing to build:** the change is in seldon's path matcher; factory gets it with its next seldon release.

Filing `06eacd88` is answered by seldon commit `7e888c79` (its id on the task branch; a rebase at the merge gives it another, under the subject `fix(SEL-304)`):
a bracket in a path pattern is read as git reads it, or refused when the configuration loads. Factory's five patterns match the same files as before.
