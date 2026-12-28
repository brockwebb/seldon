# RESULT: SEL-349, a kept branch whose diff is not UTF-8 no longer stops redrive and re-gate

**Date:** 2026-12-27. **Outcome:** done, Part A. **Answers:** seldon:78169979

No: such a branch can no longer stop another task's redrive or re-gate, and it is now re-gated and merged like any other.
A candidate that cannot be read for some other reason is named by its task id, and the others are still read.

Recall used: seldon:2026-12-22_SEL-273_a_re_merge_a_launch_hold_and_a_release_link_keep_the_bounds_their_rules_state_RESULT, seldon:2026-12-23_SEL-276_filing_cee8e866_is_answered_no_merge_gate_runs_while_a_pass_holds_the_RESULT, seldon:AD-034-R10

**Failure class:** none (no class holds seldon/commands/dispatch_worktree.py) | seen before: first | cause: `_branch_diff_key` hashed a diff that `WT.git` decoded as strict UTF-8, so a changed file with any other byte raised before the `surrogateescape` encode ran, and neither caller guarded one candidate from the next (record: docs/evidence/kept_branch_not_utf8/red.txt) | change: removes the cause | sfv: none (a deterministic decode in code)

## What changed

- **The key** is the hash of the bytes git printed. A git that fails now raises. Before, it gave every such branch the same key.
- **`WT.git`** no longer raises on a byte that is not UTF-8. In stdout the byte is carried as itself. In stderr it is spelled out
  (`\xf6`), because callers write stderr into the event store, which is strict UTF-8. This closes the kind for every caller of
  `WT.git`, so I made this change and not one more local fix.
- **One bad candidate:** any error in reading its tree, diff, rebase, task file or checks is its own failed `dispatch_regated`,
  reason `candidate_unreadable`, with the error. The log says it at every pass. The event is written once per finish and kind of
  error. `seldon dispatch regate <task>` writes it each time, since a person asked.
- **An unreadable record does not replace the last real reading**, so checks that already failed are not run again because of it.

## Keys recorded before this change

- A UTF-8 diff with no carriage return keeps its key.
- A diff with CR LF lines gets a new key: text mode had turned CR LF into LF. The cost is one extra re-gate of that branch.
- The old key could not see a change of line ends only. The new one does.

## The automatic redrive

A task whose candidate could not be read is not left to the re-gate. The redrive answers it by its own rules, once per stop. If the
re-gate itself is what could not read it, the redrive is free from the next pass, as after a failed check. A stop that is not one of
the redrive's automatic reasons still waits for a person; the log and the event name it.

## The other readers

| Reader | Can such a byte reach it | What fails | State |
|---|---|---|---|
| `gate_reach.changed_lines` | yes: a Latin-1 `.py`, or a bad byte in a comment | the gate's plan for that change | fixed, by `WT.git` |
| `events.cut_over_commit` from `_in_history` | only a past `seldon.yaml` that is not UTF-8 | opening a project whose event store is missing | open |
| `prior_art` `at_commit` | only a control file or register that is not UTF-8 | a prior-art read at a past release | open |

The other content readers were already safe. Some 14 strict helpers read only names, commit subjects or hook output; none has been
seen to fail. The full list is `docs/evidence/kept_branch_not_utf8/readers.md`. The open ones are outside this task's Touches.

## Seen, not changed

- A kept tree with uncommitted changes gets the same `dispatch_regated` event at every pass (`regate`, reason
  `uncommitted_changes`). It was so before.
- ai-readiness-kg tracks 27 text files that are not UTF-8, so it could have met this next.

## For arnold

**Nothing to build:** the fix is in seldon's dispatcher.

- **What changed:** a kept branch's diff is read as bytes, so a PDF or a Latin-1 file no longer stops the pass. A candidate that
  cannot be read is named by its task id, and the others are still read.
- **Release:** the first seldon release that contains SEL-349's merge must be the one arnold's dispatcher runs.
- **How you see it worked:** `logs/seldon_dispatch.log` gets no new line with `NOT done: 'utf-8' codec` or
  `NOT done: UnicodeDecodeError`. On 2026-12-27 it holds 42, from 21 passes.
- `*.pdf binary` in `.gitattributes` can stay. It is no longer needed for this.

## Tests

- `tests/test_a_kept_branch_with_bytes_that_are_not_utf8_is_read.py`: 13 passed. On the code before the change 12 failed, with arnold's
  two lines in the end-to-end test (`docs/evidence/kept_branch_not_utf8/red.txt`). The one that passed pins that a UTF-8 diff keeps its key.
- 26 neighbouring files: 479 passed, 1 failed. The failure was `test_a_project_with_no_dispatch_block_is_left_alone`, which forbids the
  word "committed" in an output that said my tree had "uncommitted changes". It passed once the change was committed.
- The whole suite was not run.
