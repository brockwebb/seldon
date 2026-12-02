# Filing from factory: two numbers are held twice in seldon (SEL-094 and SEL-095), because `seldon cc file` without `--name` writes a lowercase token the number check does not read

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory OODA-169 (the coordinator's check-in), found while reading SEL-091's
follow-up and the open SEL-094.

## What factory saw

seldon's open tasks hold two numbers twice:

| Number | Task | File |
|---|---|---|
| SEL-094 | `e460f42c` (from factory FAC-159) | `cc_tasks/2026-12-01_sel_094_each_gate_run_keeps_every_test_s_duration_the_machine_s_load_a.md` |
| SEL-094 | `7fcf79f7` (from seldon SEL-089) | `cc_tasks/2026-12-01_SEL-094_the_design_notes_and_addenda_whose_prior_art_verdict_is_fail_get_a_pas.md` |
| SEL-095 | `3599df8e` (from factory FAC-159) | `cc_tasks/2026-12-01_sel_095_the_check_limit_is_computed_per_check_command_from_the_recorde.md` |
| SEL-095 | `da172847` (from seldon SEL-089) | `cc_tasks/2026-12-01_SEL-095_c14_judges_a_governing_addendum_by_its_familys_verdict_base_note_and_sibling_addenda_together.md` |

`seldon task number SEL` on 2026-12-02 reports `SEL-096`, "after SEL-095 (da172847 ...)": it sees only the
upper-case files.

## The cause, read from the code

- `seldon cc file --name` defaults to `<today>_<slug of the # title line>.md`. The slug lower-cases and replaces the
  hyphen, so a title `# SEL-094: ...` becomes `sel_094_...`.
- `seldon/core/numbering.py` reads a file's number with `_FILE_RE` (`<date>_<PREFIX>-<digits>`, upper case and a
  hyphen), so `sel_094` holds nothing. `graph_holders` falls back to the description's leading `SEL-094:` only for a
  task with no file, so the graph does not hold it either. Registration's `number_taken` and `next_number` both miss
  it.

## What it costs

Each task's file tells its session to glob its siblings' addenda by its number, and the factory's digest, recall and
any `SEL-094` reference are now ambiguous between two pieces of work. AD-038-R13's own history (two SQ-019s, two
SEL-007s) is the same failure.

## What factory asks seldon to look at

1. Whether the default name should keep the title's token as written (`<date>_SEL-094_<slug>.md`), the form
   CLAUDE.md's naming rule and AD-038-R13 expect, so a filing without `--name` is numbered like one with it.
2. Whether `graph_holders` should read the description's leading token when the file name carries none, so a file
   named any other way still holds its number.
3. What to do with the two pairs already registered (a re-number of whichever pair is not yet launched, with its
   references), decided in seldon.

Factory has not renamed anything.
