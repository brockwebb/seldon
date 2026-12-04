# SEL-131: a task filed without --name keeps its title's number as written, and a file named any other way still holds its number

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-248 (the coordinator), on the `filing_unanswered` episode the factory's age watch raised for filing `a1d441e6` after 47.8 h.
**Answers:** seldon:2026-12-02_filing_from_factory_two_numbers_are_held_twice_because_cc_file_writes_a_lowercase_token
**Filing answered:** `a1d441e6`, `cc_tasks/2026-12-02_filing_from_factory_two_numbers_are_held_twice_because_cc_file_writes_a_lowercase_token.md`.
**Governing:** AD-038-R13 (a number is held once; registration refuses `number_taken`); AD-038-R20 (`seldon cc file` writes, commits and registers in one call); AD-036 (a filing is a report: R6; a return closes answered filings: R17); `~/GitHub/CLAUDE.md` section 6 naming convention (`YYYY-MM-DD_<slug>.md`, with the task's `PREFIX-NNN` token as the factory and seldon files write it). The ruling on the filing's three questions: **1 yes, 2 yes, 3 no rename** (reasons in Part A step 4).
**Failure class:** seldon:filing | seen before: 5 (FAC-168, FAC-180, SEL-082, SEL-094, SEL-095: each number is held by an upper-case file and a lower-case `<prefix>_<nnn>_` file, read on disk by factory OODA-248 on 2026-12-04) | cause: `seldon.core.filing.default_name` slugs the whole `# <title>` line, so `# SEL-094: ...` becomes `sel_094_...`, which `seldon.core.numbering._FILE_RE` does not read, and `graph_holders` reads the description only for a task with no file (record: seldon/core/filing.py:229 and seldon/core/numbering.py:127) | change: removes the cause
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: two small functions in two files and one new test file, read in context, and the suite run once (SEL-106 spent 57k on a two-comment edit with one suite run; this adds code, tests and their iteration).
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/filing.py, seldon/core/numbering.py, tests/test_default_name_keeps_the_task_token.py

## Part A: the default name keeps the token, and the graph reads a holder's description when its file name carries none

1. Read the filing named in **Filing answered**, `seldon/core/filing.py` `default_name` and `file_task`,
   `seldon/core/returns.py` `slug`, and `seldon/core/numbering.py` (`_TOKEN`, `_FILE_RE`, `_DESC_RE`, `file_token`,
   `description_token`, `graph_holders`, `file_holders`, `next_number`). Write the test first (`~/GitHub/CLAUDE.md`
   section 5): it fails on main, then the change makes it pass.
2. **The default name.** When the `# <title>` line begins with a token `_DESC_RE` reads (for example
   `# SEL-094: each gate run ...` or `# FAC-180 (idea): ...`), `default_name` returns
   `<today>_<TOKEN as written>_<slug of the rest of the title>.md` (`2026-12-04_SEL-094_each_gate_run_....md`), so
   `file_token` reads the same number registration and `next_number` check. A title with no token keeps today's
   form. The slug's length bound, if any, applies to the rest of the title, not to the token. The renumbering that
   `seldon cc file` does on `number_taken` (title, file name and RESULT path) must still find and rewrite the token
   in a default name; confirm it with a test.
3. **The graph holder.** In `graph_holders`, when a task's `source_file` carries no token (`file_token` is None),
   read `description_token` of its description, so a file named any other way, these five pairs included, still
   holds its number in `number_taken` and `next_number`. A file whose name carries a token keeps the file's token.
4. **The pairs already registered: no rename.** Of the five pairs (FAC-168, FAC-180, SEL-082, SEL-094, SEL-095),
   read each task's state with `seldon task show` and say it in the RESULT. Rename nothing: a rename rewrites a
   registered task's `source_file`, its RESULT's path and every reference in other repositories' records, and the
   work under the duplicate numbers has run; step 3 already stops a sixth. If any of the lower-case ten is still
   `proposed`, name it in the RESULT's `## For factory` section, so the factory's next check-in can supersede it
   and re-file it under a new number.
5. Tests in `tests/test_default_name_keeps_the_task_token.py`: a titled-with-token default name; a title with a
   parenthetical before the colon; a title with no token; `number_taken` refusing a registration whose number is
   held only by a lower-case-named file's description; renumbering on `number_taken` rewriting the default name's
   token. Run `python -m pytest tests/ -v` once before the commit and say its counts in the RESULT.
6. The RESULT carries a `## For factory` section with a `**Title:**` header (the SEL-052 form) saying what changed,
   so its return closes filing `a1d441e6`.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_default_name_keeps_the_task_token.py -q` passes.
- `check: /opt/anaconda3/bin/python -c "from seldon.core.filing import default_name as d; import sys; sys.exit(int(d('# SEL-999: a title', '2026-12-04') != '2026-12-04_SEL-999_a_title.md'))"` passes.

## What NOT to do

- Do not rename, renumber or supersede any registered task or file; step 4 reports, it does not move.
- Do not widen `_FILE_RE` to read lower-case `<prefix>_<nnn>_` names: other repositories use names such as
  `v7_3_...` that are versions, not task numbers, and the description fallback in step 3 covers the registered ones.
- Change nothing in `cc file`'s flags or `--name` behaviour: an explicit `--name` is written as given.
- Write no `for_operator` item.
