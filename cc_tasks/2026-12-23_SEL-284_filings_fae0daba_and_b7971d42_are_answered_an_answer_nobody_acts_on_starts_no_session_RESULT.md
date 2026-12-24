# RESULT: SEL-284, an answer nobody needs to act on starts no session, and a declared reader of a settings file runs when one is added

**Filing `fae0daba` (returns that do nothing): fixed for the two causes code can remove.** A filing can now say its filer wants
no reply, and its answer is then recorded with no session. A return no longer waits behind an unrelated task: all 136 such
waits in factory's table would not have been written.

**Filing `b7971d42` (a new settings file runs no test): fixed.** A test declared as a reader of `scripts/*.toml` now runs when
one is added, changed or deleted. Factory has two lines to add before it takes effect there.

Recall used: seldon:2026-12-18_SEL-262_a_return_is_not_sequenced_after_a_task_the_dispatcher_blocked_and_nothing_will_move_RESULT, seldon:2026-12-15_SEL-258_filing_6321c318_is_answered_a_return_is_not_sequenced_after_a_task_whose_premise_waits_for_a_later_date_RESULT, seldon:2026-12-15_SEL-259_filing_7d2348b1_is_answered_a_source_reader_of_test_files_is_selected_when_a_test_file_changes_RESULT, seldon:2026-11-26_SEL-052_what_factory_reported_this_week_is_answered_RESULT, seldon:LESSON-004

**Failure class:** none (looked up: `return_unfiled` is a different class, and no class holds `scripts_listing_unseen_for_non_code`) | seen before: first | cause: no code asked whether a filer wants a reply and a return waited on the consumer's latest open task; and `plan` asked the declared source readers only for a code path or a test file (record: seldon/core/returns.py `latest_open`, seldon/core/gate_plan.py `plan`, both at 345dc261) | change: removes the cause | sfv: none (rules in deterministic code)

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## Part A: returns

The filing's four recommendations, decided in `docs/design/AD-036_ADDENDUM_32_a_filing_says_whether_it_wants_a_reply.md`:

| | Decision |
|---|---|
| 1. A filing says whether it wants a reply | **Built** (AD-036-R64) |
| 2. Consumer-side checks that code runs at the merge | **Deferred.** It is not small: one repository's merge would run commands in another's tree |
| 3. A return is not put behind the latest open task | **Built** (AD-036-R65) |
| 4. A finding names the task that carries it | **Built as an instruction** in the return's text. Nothing checks it |

The addendum gives the counts that would reopen 2 and 4.

**What to write now:**

- In a filing: `**Reply wanted:** no`. Any value but yes or no is refused at registration.
- In the answer's `## For <repo>` section: `**Edit needed:** <what changes>` when the consumer must change something. It makes a
  session whatever the filing says. Without it, the return to a filing that wants no reply is closed.
- In the same section: `**After:** <task>` when the work really needs another task first. The Stop gate checks the name.

The protocol now names these and `**Nothing to build:**`, and `seldon go` tells filers about the first.

**Why dropping the old order is safe.** Every consumer runs one build task at a time, oldest first, so a return still stands
behind older work that can run. It still waits for its own answer to be merged. The seven consumers' settings were read today.
With the order gone, `latest_open` and the three functions under it had no caller, so they and their tests are removed. That covers
the code SEL-258, SEL-261 and SEL-262 added to choose a predecessor.

**The replay** (`docs/evidence/returns_wanted/replay.md`): 136 of 136 waits would not have happened, and none would. That is true
by construction, because no section could name a predecessor before. The 1,865 hours are an upper bound on the saving: some of that
time was ordinary queueing. Six other waits were behind a task the return's text does name. I read those, and one needed the order.

## Part B: the declared reader

`gate_plan.plan` adds the declared readers to the table's own for a path that is not code. A path no glob names plans as
before, and so does a project that declares none.

On a throwaway clone of factory with a new `scripts/new_extract.toml`, neither test is selected as declared today, and both are with the two
entries below (`docs/evidence/settings_file_readers/factory_probe.txt`). That plan was full for another reason: factory's test table was recorded
by an older recorder than this seldon's. So the probe shows the selection, not a scoped gate.

## Evidence

| Check | Result |
|---|---|
| Part A's new test file before the change (`docs/evidence/returns_wanted/red.txt`) | 7 failed, 6 passed |
| The same file after | 13 passed |
| Part B's new test file before the change (`docs/evidence/settings_file_readers/red.txt`) | 3 failed, 5 passed |
| The same file after | 8 passed |
| 56 test files on returns, registration, the brief, the dispatcher and the gate planner, those two included | 1198 passed, 0 failed |
| `prior-art verify` of AD-036 with ADDENDUM 32 | pass. A first run with the installed seldon failed on 38 old receipts, because that release predates SEL-282's fix; every ADDENDUM 32 receipt passed in both |

The 6 and 5 that passed before the change are the cases that had to stay as they were.

The full suite was not run here. This branch's merge gate plans full, because the reach table is stale and `gate_reach.py` changed.

**Return filed:** factory FAC-587 (`917ef790`). It waits on this task alone, not on factory's open work, which is the new rule at work.
Both filings close when this task merges.

## Outside the task's Touches

- `seldon/core/dispatch.py`: the header's grammar, beside the filing's other headers.
- `seldon/commands/go.py`, `seldon/commands/cc.py`, `seldon/core/gate_reach.py`, `seldon/core/stations.py`: help text and comments.
- Five older test files that asserted or tested the old order, and one test file removed with the code it tested.

One thing is left over. `seldon.yaml` still lists `seldon/core/returns.py` for a test that no longer reads it. It is harmless, and this task may not
change the gate's configuration.

## For factory

**Title:** declare the two tests that list scripts/ for settings files as source readers
**Edit needed:** two entries under `dispatch.gate.coverage_map.source_readers` in `seldon.yaml`
**Touches:** seldon.yaml, tests/test_factory_code_selection_coverage_map.py

Your filing `fae0daba` asked for no session. This one exists only for the edit that `b7971d42` leaves.

1. Add to `source_readers` in `seldon.yaml`:
   - `tests/test_fac120.py: ["scripts/*.toml", "scripts/*.yaml"]`
   - `tests/test_extract_settings_say_the_kit_settles_its_own_spend.py: ["scripts/*_extract.toml"]`
2. They take effect once the seldon release factory runs on holds SEL-284. Before that they load and select nothing. To see
   which it is, plan a branch that adds a `scripts/*.toml`: the path reads `by: source_reader`, or `unread` before.
3. `test_every_test_file_that_lists_a_scripts_directory_is_a_source_reader_of_it` skips a probe that is not `.py`, because no declaration could
   reach one. That reason is gone, so the test can now cover `.toml` and `.yaml` too. Whether to do that is yours.

The answer to `fae0daba`, for the record; nothing here needs doing:

- Write `**Reply wanted:** no` in a filing when factory only wants the fix recorded. Its return is then closed at filing, unless the
  answer needs an edit in factory.
- A return no longer waits behind factory's latest open task. Returns already registered keep the order they were written with.
- Consumer-side checks at the merge are deferred. A return's text now asks for findings to be filed or named under `## Filed`.
- `docs/evidence/diag033/count_returns.py`, run again over returns registered after this lands, shows whether it worked: no
  return behind a task its section does not name, and fewer than 41 in 150 that start a session and do nothing.
