# SEL-224 step 1: what was observed on main before the change

Read 2026-12-10 in a worktree of `main` at `651060d3`, from the code and from seldon's event store
(`<primary>/.git/seldon/events.jsonl`, 23,834 lines at the time of reading). Scripts: `/tmp/sel224/huddles.py` and
`/tmp/sel224/all_huddles.py`, read only.

## The code

- `stations.part_criteria(text, name)` reads a Part's section through two readers, each command once, in order:
  `criteria.acceptance_criteria(section)` (items under an `Acceptance:` / `Success criteria:` label or heading) and
  `stations.bare_marked_lines(section)` (SEL-058, AD-037-R22: `check:` / `` `check: `` / `judgment:` at column 0,
  outside a fence). `bare_marked_lines` matched `^`?(check|judgment):` only, so a column-0 list item
  ``- `check: CMD` passes.`` under no label matched neither reader. Its docstring said so: "A list item is the
  Acceptance reader's." The Acceptance reader reads a list only under a label.
- The same `part_criteria` feeds the Stop gate (`stations.py` ~2314), the finish's `checks_run`, the regate
  (`dispatch_worktree.task_checks`), `unowned_checks`/`parts_section_refusal` (SEL-065) and `file_checks`
  (SEL-110's shell refusal). One reader change covers all of them, as SEL-058's RESULT found for its form.
- `dispatch._unrunnable_reading` (SEL-167) puts a Part in `parts_with_no_check_run` when none of its checks recorded
  `pass` or `fail`. SEL-167's RESULT states that this "includes a declared Part that has no checks at all".
- `dispatch._announce_unrunnable` opened a `check_unrunnable` huddle when `checks_unrunnable` or
  `parts_with_no_check_run` was non-empty. So a Part with no check opened a huddle at every finish.

## The five instances that started SEL-213's hold (2026-12-10)

| store line | huddle | task | `checks_unrunnable` | `parts_with_no_check_run` | its Stop gate (line, Part A's checks) |
|---|---|---|---|---|---|
| 23334 | 78bee539 | SEL-164 (2c1bbd23), a return | [] | ["A"] | 23326, `[]` |
| 23488 | 158467b0 | SEL-170 (6916f159), authored | [] | ["A"] | 23480, `[]` |
| 23498 | 1c74efa4 | SEL-215 (80cb67e5), authored | [] | ["A"] | 23490, `[]` |
| 23658 | 3e7aa28b | SEL-210 (2f592219), a return | [] | ["A"] | 23650, `[]` |
| 23752 | (finish) | SEL-216 (b49bb50a), authored | 1 row | ["A"] | the check names a test file the session never wrote |

SEL-216 also has an in-session station huddle at line 23745 (`stations.py` ~2344, opened by the milestone station,
not by the finish). It is a real unrunnable check, and this task leaves it as it is.

All four Stop gates in the first four rows recorded Part A with `checks: []`. So the readings in the task file hold
on main:

- For SEL-164, SEL-210 and SEL-170, Part A declares no check, so the reader is right. The huddle came from the
  announcement counting a Part with nothing to run.
- For SEL-215, the task file's lines 96 and 97 are ``- `check: test -s docs/evidence/test_ceilings/replay.md` passes.``
  and ``- `check: test -s docs/evidence/test_ceilings/decision_draft.md` passes.``. They are column-0 list items
  under `## Part A` with no label, so the reader missed them. After this change, `part_criteria` reads both (test
  `test_sel215s_two_list_checks_are_read_in_order`).

Three earlier `check_unrunnable` huddles (lines 10677, 11087, 11798, October) come from the milestone station, before
SEL-167, and carry neither field.
