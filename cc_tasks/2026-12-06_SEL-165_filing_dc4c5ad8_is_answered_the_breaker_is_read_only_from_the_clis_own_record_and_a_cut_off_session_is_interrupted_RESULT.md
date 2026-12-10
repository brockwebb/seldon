# RESULT: SEL-165, filing dc4c5ad8 is answered: the breaker is read only from the CLI's own record, and a cut-off session is interrupted

**Done.** `_classifier_reading` now parses the session's log line by line from the launch offset. It reads the
breaker only from the CLI's own channels: a `result` record's `errors` list, or a stderr line after the CLI's first
record. It never reads a `user` tool result, `assistant` text, a `result` record's `result` field or a `system`
record. At the finish, the rule reads the transport before the breaker, so a session with transport evidence is
`interrupted`. The classifier's `line` stop is now recorded only after the rule has decided, and never for an
interrupted session. SEL-110's real log tail now gives `interrupted` through the dispatcher.

All five recorded `classifier_breaker` finishes were false readings. No past record was changed.

**Date:** 2026-12-09. **Task:**
`cc_tasks/2026-12-06_SEL-165_filing_dc4c5ad8_is_answered_the_breaker_is_read_only_from_the_clis_own_record_and_a_cut_off_session_is_interrupted.md`.
There were no addenda (globbed: none). It answers filing `dc4c5ad8`,
`cc_tasks/2026-12-03_filing_from_factory_the_breaker_reading_matches_its_own_text_inside_a_tool_result_so_a_session_the_network_cut_off_is_recorded_classifier_breaker_and_not_resumed.md`.
The base was `43fa9596`.

**Recall used:** seldon:2026-11-16_SEL-040_a_session_lost_to_the_network_is_resumed_not_blocked_an_addendum_files_in_one_call_and_a_premise_can_wait_for_launch_RESULT
It shaped three things: the fixture is cut from a real log as SEL-040's `cut_fixture.py` cut HB-189's; the
end-to-end test drives the stub's `tail`; and `interruption.classify` is the transport reader run first.

## Part A

1. **The CLI's record** (`docs/evidence/sel165/record.md`).
   - **Logs.** `log_scan.py` read 2,840 logs in the seven repositories that have `logs/dispatch/`. The breaker text
     sits only in `user` records (85 logs) and `assistant` records (5). It is never in a `result` record, a `system`
     record or a plain line.
   - **Block counts.** Only seldon records any `classifier_block` events. It has two launches with three or more:
     `48f395a1` (5 blocks) and `6ab6be91` (3). Both exited 0 and merged, with no breaker record.
   - **The CLI.** The logs gave no shape, so the CLI was read. The installed binary (2.1.337) throws
     `Agent aborted: too many classifier denials in headless mode` as an `AbortError`. The turn loop catches it, and
     the run's final `result` record carries it: subtype `error_during_execution`, `is_error: true`, the message in
     `errors`.
   - **The documentation**, read on code.claude.com (the declared allowlist):
     - `headless.md`: "When a failure happens inside the run ... Claude Code prints the failure as the result on
       stdout."
     - `permission-modes.md`: at the 3-in-a-row or 20-total thresholds, a non-interactive `-p` run keeps working;
       "Claude Code doesn't stop the run".
   - **The fallback.** The count-only fallback was not needed, because the binary and the documentation give the
     shape.
2. **Test first** (`tests/test_sel165_breaker_from_the_clis_record.py`, 13 tests). The fixture
   `docs/evidence/sel165/sel110_log_tail.jsonl` comes from SEL-110's real log, cut by `cut_fixture.py`. It keeps the
   `user` record that holds the breaker text, the last model turn, the ten `api_retry` records, the synthetic
   ENOTFOUND error and the `result` record. The breaker text sits in the Edit tool's `tool_use_result.originalFile`
   of `stations.py`.
   - On the base code, copied with `git archive` to /tmp, **8 failed** (`docs/evidence/sel165/red_on_base.txt`). They
     include SEL-110's tail through the dispatcher, recorded `classifier_breaker`.
   - On the branch, all 13 pass.
   - Covered:
     - SEL-110's tail is not a breaker, and through the finish it is `interrupted`, with no classifier stop. This
       holds at 0 blocks and also at 3 blocks with the CLI's real breaker record printed.
     - Text only in a `user` tool result or in `assistant` text is not a breaker.
     - Text in a success `result.result` (the model's answer) is not a breaker.
     - The CLI's `result.errors` record is a breaker, and so is its stderr line.
     - A launch prompt's plain lines before the first record are not a breaker.
     - The reader starts at the offset.
     - The rule: breaker plus transport gives `interrupted`; breaker alone gives `classifier_breaker`; green work
       merges without asking the transport.
   - **The fakes were changed** in `tests/test_friction002_auto_mode.py` and `tests/test_disp002_breaker.py`. Each
     printed the breaker as a plain stdout line `Error: Agent aborted: ...`. No recorded log holds that line, and the
     binary builds the abort into `result.errors`. Both now print the real
     `{"type":"result","subtype":"error_during_execution","is_error":true,"errors":["Agent aborted: ..."]}`. Both
     files stay green.
3. **The change.**
   - **The reader.** `stations.breaker_in_cli_record(lines)` is the reader; it returns `result.errors`, `stderr` or
     None. `dispatch._classifier_reading` feeds it the log line by line from the offset and records `breaker_from`.
   - **The cascade.** `finish_rule.classify_finish` now asks `interruption()` before returning `classifier_breaker`
     for work that is not green. If the session was interrupted, the outcome is `interrupted`, or `interrupted_thrice`
     under AD-034-R22's cap. `_interrupted_outcome` is now shared with step 6 of the cascade.
   - **The stop.** `dispatch_worktree.finish_session` records `_classifier_stop` only after the decision, and not when
     the outcome is interrupted. Recorded before it, as it was, the stop made `interruption.classify` exclude the
     session ("stopped: classifier_breaker"), so reordering the rule alone would not have resumed it.
   - **Unchanged.** The thresholds and AD-034 ADDENDUM 02: green work merges whatever the breaker, and the green path
     never asks the transport. Both are pinned in the tests.
4. **Re-read** (`docs/evidence/sel165/reread.py` → `reread.txt`, read-only): all five were false.

   | Finish | Exit | Blocks | Where the text was | Transport evidence |
   |---|---|---|---|---|
   | `eadf9e03` DISP-001R | 0 | 3 | `user` ×5 | none |
   | `881f8fce` DISP-002 | 0 | 5 | `user` ×14, `assistant` ×1 | none |
   | `729a80ba` STD-001R | 0 | 2 | `user` | none |
   | `8315cc7a` SEL-045R | 0 | 0 | `user` | none |
   | `a11a308e` SEL-110 | 1 | 0 | `user` ×7 | ENOTFOUND, retries exhausted: `interrupted` now |

   No `dispatch_finished` record was rewritten or re-emitted.

## Files outside the Touches line

The task names `seldon/commands/dispatch.py` and `seldon/core/stations.py`. Since SEL-205, after the task was
written, the finish's cascade lives in `seldon/core/finish_rule.py`, and the stop is emitted in
`seldon/commands/dispatch_worktree.py`. "Run `interruption.classify`'s transport reading before the breaker" could
only be done there. `tests/test_finish_rule.py` pinned "a breaker asks no reader", which this task changes by design,
so that pin now expects `["interruption"]`. One rule test (two cases) was added for interrupted and interrupted_thrice
ahead of the breaker. The changed fakes in the two named test files are recorded in step 2.

## Checks

- `pytest tests/test_sel165_breaker_from_the_clis_record.py tests/test_friction002_auto_mode.py
  tests/test_disp002_breaker.py tests/test_finish_rule.py tests/test_sel040_interrupted_session_resumed.py
  tests/test_qc_chart.py -q`: 90 passed, through python-dotenv against Neo4j.
- `test -f docs/evidence/sel165/record.md`: passes.
- pyflakes on the changed files: no new warnings. Two unused imports in `dispatch.py` at lines 3961 and 3963 were
  there before this task.

## Not done, and why

- The breaker throw in the binary sits behind a second condition (`!dzo()`) that was not resolved. The documentation
  says a headless run is not stopped at the thresholds, and the two ≥3-block launches fit that. Whether CLI 2.1.337
  can still abort is therefore open. If it can, the reader takes the abort from `result.errors`; if it cannot, the
  breaker branch is now unreachable and harmless. Nothing here depends on which is true.
- The breaker's record is a dispatcher-level reading. `stations` chart rows (`row["breaker"]`) still read the
  classifier `session_stop`, which is now recorded only for a real, non-interrupted breaker.

## For factory

Filing `dc4c5ad8` is fixed once the dispatcher merges this branch. After the merge:

1. **Re-class the five past instances in factory's class lookup.** Do not count seldon's five `dispatch_finished`
   records with outcome `classifier_breaker` (`eadf9e03`, `881f8fce`, `729a80ba`, `8315cc7a`, `a11a308e`) as
   classifier-breaker trips in `kind:finish:classifier_breaker`. All five were false readings
   (`docs/evidence/sel165/record.md` section 5). The breaker text sat in a `user` or `assistant` record in each.
   `a11a308e` (SEL-110) was a network cut-off. The records themselves are unchanged; the correction is in the class
   count.
2. **Read new finishes by the new rule.** From this merge on:
   - A `classifier_breaker` finish means the CLI itself recorded the abort, in a `result` record's `errors` list or
     on its stderr. The finish reads only those two channels.
   - A session that a breaker would have stopped but that the network cut off is recorded `interrupted` and
     resumed. No classifier `session_stop` is recorded for it.
   - A factory report that counts breaker trips should count `classifier_breaker` finishes only. Do not count
     `classifier_block` totals, because a headless run that reaches 3 or 20 blocks keeps working (code.claude.com
     `permission-modes.md`).
3. **Check that the merged code is present before relying on step 2.** Run
   `grep -q "def breaker_in_cli_record" ../seldon/seldon/core/stations.py`. Use the function name, never a commit
   sha, because the dispatcher rebases.
4. **Nothing else for factory to change.** Factory's dispatch logs held the breaker text only in `user` (5 logs) and
   `assistant` (1) records, and factory records no `classifier_block` events.
