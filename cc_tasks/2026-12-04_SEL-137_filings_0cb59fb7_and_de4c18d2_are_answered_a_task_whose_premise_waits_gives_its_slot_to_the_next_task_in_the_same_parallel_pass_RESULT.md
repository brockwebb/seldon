# RESULT: SEL-137, filings 0cb59fb7 and de4c18d2 are answered: a task whose premise waits gives its slot to the next task in the same parallel pass, and the last-pass record says what the pass did

**Task:** SEL-137. **Branch:** `worktree-squishy-humming-wigderson`.
**Commits:**
- `d8bbd36c`: Part A, the change and its test.
- `83137252`: the red/green evidence.
- Then this RESULT.

**Addenda:** none (no `*SEL-137*ADDENDUM*.md` exists).

Recall used: seldon:AD-038-R46, seldon:AD-038-R27

- AD-038-R46 says the parallel pass runs station (a)'s review "as the serial pass runs it". That is the rule this change
  makes true for a waiting premise.
- AD-038-R27 (`at: launch`, with R47's wait) is why a `premise_waiting` row writes no Issue. That is the cause: nothing
  holds the row out of the next plan.
- I used SEL-065's test file (`tests/test_sel065_seven_filings.py`) as the model for the end-to-end waiting test. I
  did not read its RESULT.
- The other hits (SEL-062, SEL-126, SEL-068, AD-036-R16, AD-038-R17) did not change the approach.

Spend: 161,886 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 3,000 s), against the 0.6M
estimate.

## Part A: a waiting premise releases its slot

**What was wrong.** These are the filing's reading, confirmed in the code:
- `pass_parallel` planned first (`_plan`, then `_apply_plan` marked every deferred row not eligible). It then reviewed
  premises only for the chosen rows.
- A `premise_waiting` row writes no Issue (AD-038-R47), so c13 never holds it. The next plan chose it again, with the
  same deferrals behind it.
- The serial pass does not have this problem: `review_launches(..., want=1)` passes over a waiting row to the next one.

**What changed:**
- `seldon/commands/dispatch_worktree.py`:
  - New `_review_and_replan`. It reviews the plan's chosen rows. When a row's premise waits, it takes that row out of
    the ready set and makes the plan again in the same pass, starting from the rows as the evaluation left them
    (`_as_evaluated` takes a snapshot before the first plan writes its deferrals into c6). It repeats until every
    chosen row has been reviewed.
  - Each row is reviewed at most once per pass. A premise's check, its timeout streak (`premise_timed_out`) and its
    refusal record are therefore never repeated within a pass.
  - Each round removes at least one row, so the loop ends.
  - A re-plan can defer a row that already passed review. That row is not launched this pass. It is reviewed again
    next pass.
- `premise_false` keeps today's handling:
  - The row stays in the plan with its slot and its deferrals, and is not launched.
  - Its Issue holds it from the next pass on.
  - A pass where a false premise kept its slot still prints `nothing launched: every task this pass would launch has
    a false premise`.
  - If the only refusals are waits and a task is still deferred on the plan (for example behind a running task), the
    pass prints `nothing launched (N open, ...)` with that task's `waits (...)` line.
- `seldon/commands/dispatch.py`:
  - `review_launches` takes an optional `refusals` list. It collects `(row, premise_waiting | premise_false)` for each
    row refused on its own premises. A wait that expired, or a timeout that became unrunnable, counts as
    `premise_false`, as `_premise_review` records it.
  - Nothing it writes changed. What `premise_waiting` records (one refusal per episode, no Issue, no streak) is
    unchanged.
- The serial pass's launch logic is unchanged. It only passes `refusals` and records its outcome.

**The record (step 3).** `.seldon/dispatch_last_pass.json` keeps every field it had (`at`, `open`, `candidates`,
`claim_in_flight`, `refused`, `dirty_paths`, `lines`) and gains these:
- `outcome`: one of `PASS_OUTCOMES`: `launched`, `nothing_eligible`, `nothing_launched`, `premise_waiting`,
  `premise_false`, `stopped`, `disabled`, `lease_held`, `refused`. `_record_outcome` refuses any other value with a
  `ValueError`.
- `outcome_at`: when the pass ended.
- `outcome_detail`:
  - for `refused`: `api_key_present`, `commit_gate_not_installed`, `filing_lock`, `database_unavailable`,
    `environment_in_flight` or `launch_gates`;
  - for `stopped`: `stop_file` or `own_code_merged`;
  - for `lease_held`: the holder;
  - otherwise `null`.
- `premise_waits`: `{task_id: payload}` for the tasks whose premise waited in this pass. Each payload is as
  `dispatch status --json` shows it (the waiting premises, each `until`, and `since`).

When the record is written:
- After the review, not before it.
- A launch's outcome is written just before the launch, because an in-place launch runs its session for hours.
- A pass that ends before it evaluates the queue (stopped, disabled, lease held, refused) keeps the newest evaluation's
  fields, `at` included. So `at` is when the queue was last evaluated and `outcome_at` is when this pass ended.
- An `OwnCodeMerged` or a lost database that comes after this pass already recorded `launched` leaves `launched`
  standing (`unless_recorded_since`).
- Dry runs write nothing, as before.

Where each outcome comes from:
- Serial pass: `nothing_eligible`, `refused` (launch gates, environment), `premise_waiting` or `premise_false`, and
  `launched`.
- Parallel pass: the same, plus `nothing_launched` when tasks are eligible but all wait on the plan.
- `dispatch once`'s early exits: `refused` (API key, commit gate, filing lock, database), `stopped`, `disabled` and
  `lease_held`.

**Tests** (`tests/test_premise_wait_releases_parallel_slot.py`, 6 tests, each a real `seldon dispatch once`):
1. `max_parallel: 2`. `w` waits (`at: launch`, until 2099-01-01) and `b` waits on it (overlap, `out/shared/`).
   - One pass launches `b`, writes one `premise_waiting` for `w` and no Issue.
   - The record reads `launched`, with `w` in `premise_waits`.
   - After `b` merges, `status --json` lists `w` as eligible and waiting.
   - The next pass reviews `w` again (no new record) and records `premise_waiting`.
2. A waiting task and an unrelated one: both are reviewed and the unrelated one launches. This already worked before
   the change and still does.
3. Three tasks whose premises all wait, two of them overlapping: all three are reviewed, nothing launches and no Issue
   is written. The record reads `premise_waiting`, `premise_waits` names all three (`until` 2099-01-01), and every
   older field is present.
4. The serial pass records `nothing_eligible`, then `premise_waiting`.
5. A pass that evaluates nothing records `stopped` (`stop_file`) with the earlier evaluation's `at`, then
   `lease_held`, then `disabled`.
6. The closed set, and its refusal of `launching`.

Red on main (`910f2e6a`, a `git archive` copy): 6 failed. Test 1 failed on its launch count with FAC-173's exact line.
Test 3 failed because only the first of the overlapping waiting tasks was reviewed. Green after the change: 6 passed.
Details: `docs/evidence/premise_wait_releases_parallel_slot/red_green.md`.

**Checks:**
- `check: python -m pytest tests/test_premise_wait_releases_parallel_slot.py -q`: 6 passed.
- Full suite (`python -m dotenv -f .env run -- python -m pytest tests/ -q -n 6`, PYTHONPATH set to this worktree, on
  commit `d8bbd36c`): **5265 passed, 8 skipped, 0 failed, in 2,007 s.**
- The six dispatcher test files around these passes, run before the commit: 81 passed and 1 failed. The failure was
  `test_a_project_with_no_dispatch_block_is_left_alone`, the known trap for an uncommitted `seldon/` tree. It passes
  in the full run after the commit.

**Decision record.** None written. AD-038-R46 already says the parallel pass reviews premises as the serial pass does,
and AD-038-R47 cites Airflow's `mode="reschedule"` (release the slot) as its own prior art. This change makes the
parallel pass do what those rulings already say. The `outcome` field is a new field on a display file. It is not a
governed record, and DN-006 decision 7 (no per-pass events) is unchanged.

**Not done:**
- `8d5a7a97` (deferrals in a record) is not answered, as the task says. The new `outcome` sits beside the record's
  existing `lines` and does not list deferrals.
- de4c18d2's ask 3, a `seldon cc file` notice that an `at: launch` date premise will wait until its date, is not
  built. It was not one of this task's steps. Since this change a waiting premise no longer holds other work, so the
  notice would only say when the task launches, not warn of a stall.

**Returns:** `seldon cc return <task>` filed factory FAC-264 (task `c52b38a6`,
`factory/cc_tasks/2026-12-04_FAC-264_filings_0cb59fb7_and_de4c18d2_are_answered_a_task_whose_premise_waits.md`) from the
section below. Filings `0cb59fb7` and `de4c18d2` stay open until this task merges (`filings_close_at_merge`).

## For factory

**Nothing to build.** What landed:
- A parallel pass now gives a waiting premise's slot to the next task in the same pass.
- `.seldon/dispatch_last_pass.json` now carries `outcome`, `outcome_at`, `outcome_detail` and `premise_waits`.

**Filing 0cb59fb7's three questions:**

1. **Does a task whose premise waits hold the candidates after it?** It was not meant to, and since SEL-137 it does
   not. The parallel pass took the waiting task's slot from its plan and reviewed only that plan's choices. So FAC-173
   kept its slot and the tasks deferred (overlap, exclusive) behind it on every pass. No rule (paths, order or the
   pass ending) intended that. It was the pass reviewing premises after planning. Now a waiting task is taken out of
   the plan and the plan is made again in the same pass, as the serial pass already did. A task whose premise is
   *false* (with an Issue) still keeps its slot for that one pass, and its Issue holds it from the next.
2. **How to register work not due until a date.** Since SEL-137, a launch premise with the date in its statement
   works and stands in the queue harmlessly:
   - Use FAC-173's own line: a premise whose statement names the date (`2026-12-16 or later`), a date-test command,
     and `at: launch`.
   - It waits with no Issue and holds no other task. It is shown under `premise_waits` with `until: 2026-12-16`, and
     it launches on the first pass on or after that date.
   - Its wait timeout (`dispatch.stations.premise_wait_timeout_s`, 7 days by default) counts from the date, not from
     registration.

   Filing on or after the date, or a plan item's date wait, still works. It also keeps the task out of the queue
   views until then. Use it when the task should not appear in `status` at all.
3. **Is a pass that launches nothing visible in a record?** Yes, now. `.seldon/dispatch_last_pass.json` has
   `outcome`, one of `launched`, `nothing_eligible`, `nothing_launched`, `premise_waiting`, `premise_false`,
   `stopped`, `disabled`, `lease_held`, `refused`. It is written after the review on every non-dry pass, including
   the ones that evaluate nothing. Beside it:
   - `outcome_at`: when the pass ended. `at` is when the queue was last evaluated.
   - `outcome_detail`: for example `stop_file`, `filing_lock`, `database_unavailable`.
   - `premise_waits`: `{task_id: {waiting: [{line, statement, until, ...}], since, ...}}` for the tasks that waited
     this pass.

**De4c18d2's asks:**
- Ask 1 is built, with the test it asked for (`tests/test_premise_wait_releases_parallel_slot.py`, `max_parallel: 2`).
- Ask 2 is answered by the `outcome` field. It covers the code and the waits. The deferrals stay with `8d5a7a97`.
- Ask 3, a `seldon cc file` notice for a dated `at: launch` premise, is not built. It was not one of SEL-137's steps,
  and since a waiting premise no longer holds other work, the notice would only say when the task launches. Refile it
  if factory still wants it.

**What factory can do with it:** the age watch can read `outcome` (and `outcome_at`, `premise_waits`) from
`.seldon/dispatch_last_pass.json` instead of parsing the nine line forms DIAG-004 counted. A stall like FAC-173's
would now read as `outcome: launched` with `premise_waits` naming the waiting task. If no build launches, it would read
as repeated `nothing_launched` or `premise_waiting` with an unchanged `premise_waits`. Seldon merges this; factory's
reader is factory's to change.
