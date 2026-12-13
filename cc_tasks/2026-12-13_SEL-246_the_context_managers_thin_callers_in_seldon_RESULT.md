# RESULT: SEL-246, the context manager's thin callers in seldon

**Task:** 34ab2540. **Branch:** `worktree-fluttering-humming-micali`. **Part A:** done.
**Built:** seldon now calls factory's context manager once per launch, through `recall.context_command`. It prints the unit's sections in the launch prompt and places the unit's reader as a `PostToolUseFailure` hook. After the session it folds the reader's push file into one `recall_pushed` record. seldon never imports factory's code.

**Tests:** 22 tests in `tests/test_the_context_managers_thin_callers_in_seldon.py`. The red run (`docs/evidence/context_manager_callers/red.txt`) was committed first (`c61174db`); all 21 tests that existed then failed. The task's named files then ran together: **200 passed, 1 skipped in 504 s** (`green.txt`). The skip is the opt-in live-CLI probe in `test_friction002_worktree_only.py` (`SELDON_LIVE_CLI_TESTS`).

**Real launch:** the dispatcher's call ran against factory's real unit (`runs.md`). It exited 0 in 10.8 s (8.6 s alone) and gave three source ids. The reader hook it placed pushed `seldon:LESSON-002` for an error containing `check_needs_shell`, and the fold recorded that one push.

## What was built

- **`seldon/core/recall.py`**
  - `context_settings` reads `recall.context_command` and `recall.context_timeout_s` from the repository's own `recall:` block.
  - `context_launch` runs the command with JSON on stdin (`task_file`, `moment: launch`, `repository`, `session_log_dir`). It checks the output against FAC-426's shape and never raises.
  - `context_event_fields` is what `dispatch_launched.context` records: the command, its exit and the source ids. On failure it records `error` and the first stderr line. When the key is unset it records `context_command: unset`.
  - `context_block` and `task_prompt_block(..., context=)` print the sections, each heading then its lines, after the Recall block. The Recall block itself is unchanged.
  - `reader_argv` gives the reader command, if the unit returned one.
  - `fold_pushes` builds the `recall_pushed` payload: the lessons pushed (time, event, key, session), and the reader's failure lines grouped by `what`. A missing push file counts as zero pushes. An unreadable line is kept under the kind `push_line_unreadable`.
  - `EVENT_PUSHED = "recall_pushed"` is defined beside `recall_listed` and `recall_used`.
  - None of the existing selection, audit, R49 or R50 code changed.
- **`seldon/commands/dispatch.py`**
  - `_session_settings(..., reader_command=)` places the unit's line verbatim (`shlex.join`) as a `PostToolUseFailure` command hook, and places nothing when there is no reader. The `Stop`, `PermissionDenied` and `PreToolUse` hooks are unchanged (tested).
  - `_context_for_launch` makes the per-launch directory `<dispatch.log_dir>/context/<child session id>/` and calls the unit. A failure is also printed to the pass's stderr.
  - The serial launch (`_launch_inplace`) now mints `child_session_id` before the prompt, because the directory is named by it. It records `context` in `dispatch_launched` and carries it in `extra`.
- **`seldon/commands/dispatch_worktree.py`**
  - `worktree_prompt(..., context=)` passes the sections into the prompt.
  - The parallel launch (`_start_claimed`) makes the one call and records it. `"context"` was added to `LEASE_EXTRA_KEYS`, so the supervisor (`_supervise`) reads it from the lease instead of calling the unit a second time.
  - `finish_session` calls `_fold_context` first, so the `recall_pushed` record is written whatever the finish then decides.
- **`seldon/core/sync.py`**: `recall_pushed` is added to the audit-only events, as `recall_listed` and `recall_used` are, so a replay does not warn on it.
- **`seldon.yaml`**
  - `recall.context_command: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/context_manager.py launch`
  - `recall.context_timeout_s: 30`. Basis, also in the comment: FAC-426 measured 8.5 s; 30 s is about 3.5 times that.
- **The register** (pending files, numbered at merge):
  - `seldon:AD-036-R53` is amended. ADDENDUM 31's amendment 31.1 had named `recall.context_command`; the amendment now states the key, the unset and failed records, the hook placement and `recall_pushed`, citing DN-029 section 2.
  - `seldon:LESSON-004` (`seldon decision lesson`) keeps LESSON-001's statement and source (`docs/evidence/sel185/demand.md:85-87`).
    - It is keyed on `session` and on `error:git commands must stay in its own worktree`. That is a 42-character span of the guard's current text (FAC-420 table, row `guard_cd_and`, and its `hook_log.jsonl`).
    - FAC-420's table is attached as a receipt. The lesson CLI takes one `--source`, so the table could not be added as a second source.
  - `seldon:LESSON-001` is superseded by LESSON-004 (`seldon decision supersede --by`). `seldon decision check`: register clean.

## Decided here, with grounds

- **One directory per launch, named by the child session id.** The unit names its files `context_index.json` and `context_pushes.jsonl` under whatever directory it is given. If two sessions shared `logs/dispatch/`, they would share one push file and the fold could not tell their pushes apart. With one directory per launch, the fold reads exactly one launch.
- **The key is not inherited through `ref:`.**
  - factory, aacps-ai-policy, critical-thinking-ai and hazbrief-mcp reference seldon's `recall:` block. If the key were inherited, those repositories would start calling the unit at merge.
  - DN-029 section 2 says each repository sets the command in its own `seldon.yaml`, and the task says other repositories' keys are the check-in's to file. So the context keys are read from the block as written, and this is tested.
- **No fold when no reader was placed** (key unset, or the call failed). The launch event already records why, and there is no push file to read.
- **A malformed key does not stop the launch.** It becomes the recorded `error`, on the same footing as a failed command, because DN-029 section 1 makes the unit "a sensor, never a stop".

## Outside the Touches header

`seldon/commands/dispatch_worktree.py` holds `worktree_prompt`, the parallel launch, the supervisor and `finish_session`, so the callers could not be placed without changing it. `seldon/core/sync.py` holds the audit-only event list.

## Not done, and why

- **Other repositories' keys:** not set, as the task says.
- **LESSON-004 in the unit's output:** the unit reads the primary checkout's register, so the real run still listed LESSON-001. LESSON-004 and the supersession reach the unit when this branch merges.
- **LESSON-004's statement** still quotes 'too complex to verify', because the task said the statement stays LESSON-001's. Rewording it to the current guard text would take a `seldon decision amend --changes statement:` from whoever decides it.

## For factory

- File `recall.context_command` and `recall.context_timeout_s` in each other repository's own `seldon.yaml` `recall:` block: factory, squiddy, arnold, hazbrief-mcp, aacps-ai-policy, critical-thinking-ai and ai-readiness-kg. A `ref:` to seldon's block does not carry them.
- File the plan's W5 (DN-029 task 5): the unit's flowsheet block and readings page. It can read `dispatch_launched.context` (command, exit, source ids, error) and `recall_pushed` (pushes per session, failures by kind) from each repository's event store.
- H1 (DN-029 task 6) can be read only on sessions launched after this merge, and only on LESSON-004 (the successor key). LESSON-001's key never fires on CLI 2.1.346.
- Optionally, reword LESSON-004's statement away from 'too complex to verify' (see "Not done").

Recall used: none. The hits were read: SEL-245 (the prior SEL RESULT), DN-003, SEL-223R, LESSON-001, SEL-185, AD-036-R53, AD-036-R57 and AD-028. AD-036-R53 is the record amended here, LESSON-001 the one superseded, and SEL-223R's records show how ADDENDUM 31 amended R53. All three were named by the task itself, so none changed the approach.
