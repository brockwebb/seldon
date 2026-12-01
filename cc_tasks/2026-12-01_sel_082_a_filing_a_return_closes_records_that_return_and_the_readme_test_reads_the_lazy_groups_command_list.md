# SEL-082: a filing a return closes records that return, and the README test reads the lazy group's command list

**Status:** proposed
**Author:** REVIEW-006 (a dispatched session that did not write the reviewed code), 2026-12-01, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1
**Found in:** seldon:docs/reviews/2026-12-01_REVIEW-006_review_617_changed_lines_of_seldon_code_merged_since_2cf974c1/review.md#F-02
**Governing:** AD-036-R16, R17 and R18 as amended by AD-036-R36 (`docs/design/AD-036_ADDENDUM_19_one_return_answers_every_filing_its_task_answers.md`): one return answers every filing its task answers, and a filing named after the return was filed is closed by that return. This task keeps that rule and records it; it does not reopen it (REVIEW-006 F-01 declined that).
**Prior art:** W3C PROV-O `prov:wasInvalidatedBy` / `prov:wasGeneratedBy` (a state change records the activity and entity that caused it); Click's `MultiCommand.list_commands` (the documented way to enumerate a lazy group's commands).
**Spend:** est. 300k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/returns.py, seldon/core/artifacts.py, seldon/commands/cc.py, tests/
**Parts:** A 1.

REVIEW-006 found these in the code merged between 2cf974c1 and 6b9cfda7 (SEL-074, SEL-075, SEL-079). This task remediates F-02 and F-08, each an Issue. Neither is of a class the review could fix itself. Each fix carries a test that fails first.

## Part A: the closure names its return, and one test stops depending on load order

- F-02: `close_filing` (`seldon/core/returns.py:497`) takes `rel_path` and never uses it; `walk_to_completed` records no link to the return. On the existing-return path (`seldon/core/returns.py:633-639`) a filing added by `--answers` is closed by a return written before it was named, whose text does not mention it, and the answering task's `answers_external` (`seldon/commands/cc.py:1608`) is never updated with it. Record the closing return on each filing it closes (the return's consumer path and the answering task's id, as a property on the filing or in the walk's event payload), and append every filing `_close_each` closes to the answering task's `answers_external`. Test: a re-run with `--answers <a second filing>` leaves that filing `completed` carrying the return's path, and the answering task naming both filings.
- F-08: `tests/test_sel073_part_b.py:244` asserts against `set(cli.commands)`. Since SEL-079's `LazyGroup` that set holds only the commands already loaded, so the test fails when run alone (`pytest tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships -p no:randomly -p no:xdist`: 6 commands reported missing) and passes only after an earlier test in the worker loaded them. Read `cli.list_commands(click.Context(cli))` instead, and add a test that no test under `tests/` reads a `LazyGroup`'s `.commands` for its full list.

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel082"` passes.
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships -q -p no:cacheprovider -p no:randomly -p no:xdist` passes.

**This task may not:** refuse an `--answers` value that adds a filing (AD-036-R18 as amended by R36 allows it; REVIEW-006 F-01), or touch another repository.
