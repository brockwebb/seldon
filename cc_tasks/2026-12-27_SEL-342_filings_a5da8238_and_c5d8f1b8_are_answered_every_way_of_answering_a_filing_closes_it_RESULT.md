# RESULT: SEL-342, every way of answering a filing closes it when the work merges

**Date:** 2026-12-27. **Outcome:** done, Part A. **Answers:** seldon:a5da8238, seldon:c5d8f1b8

A filing named only by a session's `seldon cc return --answers` now closes at the merge. A task that replaces another now takes over
the filings the first one was to answer, and owes the return for them.

**Five filings had been left open:** two in seldon, one in factory, two in icsp_notebook. Seldon's two are closed. The other three
need one command in each repository, given below.

Recall used: seldon:2026-12-05_SEL-152_seldon_rules_on_ten_filings_that_have_waited_each_gets_its_fix_task_or_a_recorded_decline_RESULT, seldon:AD-036-R16, seldon:AD-036-R17, seldon:2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge_RESULT, seldon:LESSON-004

**Failure class:** none (no class holds close_at_merge or seldon/commands/task.py) | seen before: first | cause: what a task answers is kept in its header and in its `answers_external` record, and the merge and the supersede each lost what only the record held (record: docs/evidence/filing_closes_every_way/left_open.md) | change: removes the cause | sfv: unclassed

## What changed

- **Both causes were on main,** as the filings said.
- **The merge** reads the header and the record. So do `seldon cc complete`, `seldon cc return` and the Stop gate, through one
  function (`resolve_all` in `seldon/core/returns.py`). A task with neither still does nothing.
- **The supersede** moves the filings that are still open onto the replacing task, in the same append, and prints what moved. It
  is done in `transition_task`, so `task supersede`, `task update --state superseded` and the MCP tool all do it. The MCP tool
  `seldon_task_update` refuses that state, and the dispatcher supersedes nothing itself.

## The cases the task asked me to decide

| Case | What happens |
|---|---|
| The old task had already filed its return | The new task files its own; the old return names a branch that never merged. The command names the one left over |
| The new task answers a filing from another repository | Not carried, since a task has one return. The command says what stays open |
| The new task is finished and has a return | The filings close at once by it |
| The new task is finished with no return | They are carried, and the command names the `seldon cc return` to run |
| The new task is withdrawn, superseded or rejected, or none is named | Not carried; the command says what stays open |

Nothing here refuses a supersede. A replacing task with no header can now be held `return_unfiled`, which is R16's existing rule and
what the task asked for.

## Filings left open

`docs/evidence/filing_closes_every_way/left_open.md` has the detail; `survey.py` beside it reads all 20 graphs again.

- **seldon, closed here:** `d5747148` (answered by SEL-161) and `cdeb2ec7` (SEL-166, landed by SEL-221). Both answers are on main
  and both returns were already in factory.
- **factory, open:** `552a6989` (FAC-681).
- **icsp_notebook, open:** `6e3aabf5` and `466cd51e` (ICSP-001).

## Tests

- `tests/test_every_way_of_answering_a_filing_closes_it.py`: 16 tests. 15 failed before the change (`red.txt`); the other holds
  that a task answering nothing does nothing.
- 335 tests pass on the final code: these, the two files the task names, and the files on returns, filings, the Stop gate, the
  merged finish, the MCP tools and the task lifecycle.
- Fourteen more files, on the finish and completion, passed just before a last rearrangement inside `returns.py`. That
  rearrangement kept two internal names `tests/test_sel135_landed_sweep_and_finish_path.py` replaces, so no older test was edited.
- The whole suite was not run; the merge gate selects for this change.

## Records

AD-036 ADDENDUM 36 amends AD-036-R17 and AD-036-R16, with two pending decision records.

**The number to watch:** filings still open whose answering task is completed or superseded. Five today; none should be added once
the release that holds this is `current` in the answering repository.

**Files outside Touches:** `seldon/core/artifacts.py` (the supersede's one place), `seldon/mcp_server.py` (it dropped the lines the
supersede returns), `seldon/domain/research.yaml` (the property's description), `docs/conventions/dispatched_session_protocol.md`
(what a task answers). `seldon/commands/task.py` needed no change.

## For factory

**Title:** close the three filings whose answers had already merged
**Spend:** est. 0.05M tokens. Basis: two commands and a RESULT.
**Edit needed:** filing `552a6989` in factory's graph, and two in icsp_notebook's, are still open though their answers are finished.

Both of your filings are fixed. A filing named by `seldon cc return --answers` closes at the merge, and a replay takes over what the
task it replaces was to answer, so a replay needs no `**Answers:**` header.

1. In `/Users/brock/GitHub/factory`, run `seldon cc return 79d34489 --answers factory:552a6989`. Its return, FAC-685, is already
   filed, so this only closes the filing.
2. In `/Users/brock/GitHub/icsp_notebook`, run
   `seldon cc return fc546228 --answers icsp_notebook:6e3aabf5 --answers icsp_notebook:466cd51e`. Its return is your FAC-434.
3. When a check-in supersedes a task, read what `seldon task supersede` prints. If it says a filing is still open, or names a
   `seldon cc return` to run, that is the step left to do.
