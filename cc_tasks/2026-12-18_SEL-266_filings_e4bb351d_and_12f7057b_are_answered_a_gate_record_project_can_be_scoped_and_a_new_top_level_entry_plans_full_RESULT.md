# RESULT: SEL-266, filings e4bb351d and 12f7057b are answered: a gate_record project can be scoped, and a new top-level entry plans full

**What a squiddy merge can run once this merges.** A squiddy merge can run seldon's scoped gate: the slices, the
reach table and the budget from `dispatch.gate`. The kit pass runs only when the plan is full, in the task's
worktree, with its line committed on the branch. The whole kit pass runs as R38's scheduled run on main, which
commits its ledger line on main as its own record commit. This holds only once squiddy declares
`dispatch.gate_record.at: scheduled`. Until then nothing changes for squiddy: `at` defaults to `merge`, today's
behaviour. A branch that adds or removes a top-level entry now plans full: `coverage_forced: new top-level entry
<name>` (seed S12).

**What squiddy still has to do:**
1. Re-run SQ-230's seed check against this commit, seed S12 first.
2. If it misses nothing the forced set cannot name, R-400 item 4's conditions hold. Make the switch in squiddy's
   `seldon.yaml`: `gate_record.at: scheduled`, the slices, the table, the 250 table unit-second allowance and the
   daily run.
3. Remove `gate_command` if one is ever added. Under `at: scheduled` the record is the full tier, and the loader
   refuses both together.

**Failure class:** none (two gaps a consumer's seed check found before switching on; nothing failed on main) | seen
before: first | cause: the plan was made only on the `gate_command` path, and `load_gate_config` refused slices
without a `gate_command`, so a `gate_record` project ran its whole record at every merge; and
`gate_reach.Table.readers` never asked for a listing of the repository root, so a new top-level entry selected nothing
(record: squiddy docs/evidence/sq230/seeds.md, seed S12; squiddy
cc_tasks/2026-12-17_SQ-230_what_a_squiddy_merge_runs_is_settled_from_a_replay_and_the_switch_is_filed_RESULT.md
item 3) | change: removes the cause | sfv: none (a missing case in deterministic code)

Recall used: seldon:2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT, seldon:2026-12-08_SEL-196_seam_6_the_gate_record_is_extracted_as_a_rule_and_tested_in_process_RESULT, seldon:AD-034-R16

- SEL-175: the scheduled run's ledger commit copies `record_reach`'s pattern. It copies the file from the scratch
  checkout into the primary, commits it alone with `D.commit_paths`, and restores the primary when the commit fails.
- SEL-196: the new decisions are rules in `gate_record_rule.py`, tested in process.
- AD-034-R16: the full-tier record reuses the round's own record step, `_ensure_record`, unchanged.

## What changed

### Part A: a new top-level entry makes the plan full (filing 12f7057b, its first choice)

- New function `gate_plan.new_top_level_entries(changed, main_top, branch_top)`. It returns the first segments that
  either main's root listing (at `base`, not the fork) or the branch's root listing (`git ls-files -co
  --exclude-standard`) lacks, each once.
- `gate_plan.plan` adds `coverage_forced: new top-level entry <name>` for each one, so the plan is full.
- The rule applies wherever slices are declared, with or without a reach table. A slice's declaration covers the
  paths it names, not the root's listing. Without a table, the filing's README would have been `declared_none` under
  a `**/*.md: tests none` slice.
- `_top_level` raises `GateConfigError` when git cannot list `base`. The callers then plan full (`plan_failed`), as
  before.
- `gate_reach.Table.readers` is unchanged. Its docstring now says the root's listing is handled by the planner.
- Tests: `tests/test_sel266_a_new_top_level_entry_plans_full.py`, 9 cases:
  - a new directory, a new file, and the no-table case all plan full;
  - an edit under an existing entry, removing one file of an entry that stays, and an entry main gained after the
    fork all plan as before;
  - removing a whole directory or a top-level file plans full;
  - each entry is named once.
  - Red before the change: `docs/evidence/sel266/red_a.txt`, 6 failed and 3 passed. The 3 that passed are the
    plans-as-before cases.
- Replay: `docs/evidence/sel266/replay_a.md`, with its script and rows beside it.
  - Seldon's landed merges from 2026-12-04T00:08Z to 2026-12-18T08:07Z: 154 merges, 0 skipped. The rule fired on
    **0**, so **0 plans changed**. The task predicted none or nearly none.
  - Method bound: `base..tip` is an upper bound of the planner's input, so zero on it means zero.

### Part B: a declared pass record can be the full tier and the scheduled run (filing e4bb351d, its first choice)

**Config.** New key `dispatch.gate_record.at`, checked by `gate_record.parse`:
- `merge`: the default, and today's behaviour.
- `scheduled`: the new value.
- Anything else is refused.

**Rules** (`gate_record_rule.py`, AD-041 pure functions):
- `records_at_merge(decl)`: whether the record is every merge's gate.
- `full_tier(gate_command, decl)`: what runs a full plan. `gate_record` under `scheduled`, else `gate_command`, else
  None.
- `gate_step(tier, ...)`: `scoped`, or the full tier.
- `scheduled_reading(row_outcome, appended, commit)`: the outcome is read from the pass field of the newest appended
  line for main's head:
  - `unrunnable` gives fail (`gate_unrunnable`);
  - `stalled` gives timeout;
  - no line for main's head gives fail (`no_line`).

**Load** (`dispatch.load_dispatch_config`, `gate_plan.load_gate_config(record_full=...)`):
- Slices are accepted with no `gate_command` when the record is the full tier.
- `gate_command` beside `at: scheduled` is refused as two full tiers.

**Merge round** (`seldon/commands/dispatch_worktree.py`):
- `_ensure_record` before evidence runs only under `at: merge`.
- Under `at: scheduled`, `_gate` plans as for a `gate_command` project:
  - A scoped plan runs the selected tests and never the record command.
  - A full plan goes to `_gate_by_record`:
    - It runs the round's record step, `_ensure_record`: the ledger is read first, the command runs only when no
      line covers the tip, and its line is committed on the branch.
    - It writes one full `gate_run` (step kind `gate_record`).
    - It returns `record`, and the tip becomes the ledger commit, or it returns `record_block`, which the round
      blocks on with the record's own reason (`pass_unrecorded`, `gate_unrunnable`, `uncommitted_changes`).
  - Under the filing lock, a full plan writes `gate_record_pending` for the pass's record step.
    `record_ready_under_lock` hands the worktree over under `scheduled`.
- Other call sites:
  - The re-gate is available when `full_tier` is not None.
  - `ungated` applies when there is no full tier.
  - The under-lease coverage check applies only to a merge-time record.
  - `merge.gate_record` names whichever record ran.

**Scheduled run** (`seldon/commands/dispatch_gate.py`):
- `run_scheduled` needs a full tier, and `maybe_run` and `launch_hold` gate on the same.
- Under `scheduled`, the new `run_record` does the following:
  - It runs the record command in the checkout of main's head. It uses the merge round's runner, under the computed
    limit, the declared interpreter and the stall bound.
  - It reads the line.
  - It commits the ledger on main as its own record commit (`_commit_ledger_on_main`). The subject is "gate_record:
    <outcome> recorded for <sha> in <ledger> by the scheduled run". A fail line is committed too.
  - It refuses to overwrite a ledger that main moved during the run (`ledger_moved`).
  - The `gate_run` carries `gate_record`, and R39's closure opens and lifts on the line's pass field.
- The reach-table re-record (SEL-175) still follows a passing run.

**Not built: the filing's third ask**, a forced condition for an environment package. Squiddy's scheduled pass and its
pass before a pin moves cover that case, as squiddy DN-071 says.

**Tests:** `tests/test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge.py`, 15 cases, in process against
the rule and against `_gate` and `run_scheduled` in a throwaway repository:
- `at` defaults and validation;
- `at: merge` unchanged;
- the `scheduled` rule and the reading;
- the dispatch block loads, and the two-full-tier refusal;
- a scoped plan runs tests and no record;
- a full plan runs the record and commits its line on the branch;
- a failing record blocks with its reason;
- the filing lock defers;
- the scheduled run commits its line on main as its own commit;
- red opens the closure and green lifts it;
- `maybe_run` runs only for `scheduled`;
- a moved ledger is not overwritten.

Red before the change: `docs/evidence/sel266/red_b.txt`, 15 failed.

### Existing fixtures changed (Part A)

Three dispatcher fixtures had branches that wrote under a top-level directory their main lacked. They now plan full,
by the new rule. Each fixture's main now carries the entry, so the tests still test what they named:
- `tests/test_sel055_scheduled_gate.py`: `docs/`, `notes/`.
- `tests/test_sel041_gate_call_sites.py`: `docs/`, `lintme/`, `out/`.
- `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`: its plan excludes the primary's untracked
  store, as a linked path is excluded.

## Verification

- `tests/test_sel266_*`: 24 passed.
- Every test file that reaches the changed code, 41 files: the `gate_record`, scheduled-run, merge-round, planner and
  `load_gate_config` users, run with `-n 6`. 751 passed and 3 failed. The 3 were the `test_sel041_gate_call_sites.py`
  fixture cases above; after the fixture change that file gives 5 passed.
- Re-runs: `test_gate_record_rule.py`, `test_sel024_gate_record.py` and the SEL-266 tests after the docstring edits:
  59 passed. `test_dispatch_serial_transcript.py`, the one slice-declaring test file outside that set: passed.
- Acceptance: `test -f docs/evidence/sel266/replay_a.md` and `test -f docs/evidence/sel266/red_b.txt` both hold.
- Seldon's own gate configuration is unchanged (`seldon.yaml` untouched), and no project's data was changed.

## Deviations, stated

- **Touches.** The header names `seldon/core/merge_round.py` and `seldon/core/scheduled_gate.py`, which do not exist.
  The merge round and the scheduled run are `seldon/commands/dispatch_worktree.py` and
  `seldon/commands/dispatch_gate.py`; those were changed. The three fixture files above are also outside the header.
- **No AD addendum was filed** for `gate_record.at`. The task names none, and says it adds no new pattern. The rule
  text is in `gate_record.py`'s and `dispatch_gate.py`'s docstrings and in `gate_record_rule.py`. An AD-034 addendum
  recording R16 as amended by `at` is left for the register's owner.
- **`seldon gate run --full` by hand** in a `scheduled` project has no `gate_command` to run and says so
  (`GateConfigError`). `seldon gate main` runs the record as the full tier through `run_scheduled`.

## Monitoring

- **Part A.** Count the `gate_run` records whose `reasons` hold `coverage_forced: new top-level entry`, in each
  project's event store. Predicted: about 0 per two weeks, against seldon's replay and squiddy's 0 of 110.
- **Part B.** Squiddy's first seven days of merge-gate seconds after its switch, against SQ-230's replay: a median of
  34 s of tests per merge, against 36 minutes today. The record is the `gate_run` rows with call site `merge_gate`
  in squiddy's store, and the scheduled runs' ledger lines in `kit/ledger/passes.jsonl` on main.

## For squiddy

Filings `e4bb351d` (a `gate_record` project cannot be scoped) and `12f7057b` (a new top-level path selects nothing)
are both closed at the seldon commit that merges SEL-266.

What seldon now does:

1. **`dispatch.gate_record.at`** takes `merge` (the default, today's behaviour, so nothing changes until you change
   your data) or `scheduled`. Under `scheduled`:
   - The merge round plans its gate from `dispatch.gate` (slices, reach table, budget) as for a `gate_command`
     project.
   - A scoped plan runs the selected tests and never `record-pass`.
   - A full plan (anything the selection cannot vouch for) runs `gate_record.command` in the task's worktree. Its
     line is committed on the branch, as `branch_line: commit` does now. It is one full `gate_run` record.
   - The scheduled run on main (R38) runs `gate_record.command` in a checkout of main's head and commits the line it
     appended to `kit/ledger/passes.jsonl` on main as its own record commit, so R-185 and R-188 find the pass on main.
     R39's red or green closure is read from that line's `payload.passed`. A fail line is committed too. The run
     refuses to overwrite a ledger a merge moved during it (`ledger_moved`).
   - `dispatch.gate_command` beside `at: scheduled` is refused at load: the record is the full tier.
2. **A new or removed top-level entry plans full.** The reason is `coverage_forced: new top-level entry <name>`. It
   is compared with main's root (not the fork) and the branch's root, so seed S12 (`sq230_seed_top_level/README.md`)
   now plans full. Seldon's own 154 merges of the last 14 days fired it 0 times.
3. **Not built:** your third ask, a forced condition for an environment package (`environment_pins.seldon.commit`).
   As your DN-071 says, the scheduled pass and the pass before a pin moves cover a moved seldon.

What squiddy does next:

1. Re-run SQ-230's seed check against this seldon commit, seed S12 first.
2. If nothing is missed that the forced set cannot name, R-400 item 4's conditions hold. Make the switch in squiddy's
   `seldon.yaml`, in `dispatch:`:
   - `gate_record.at: scheduled`;
   - `gate.slices` with `gate.test_command`;
   - `gate.coverage_map` (the table, with `record`);
   - `gate.budget` at the allowance of 250 table unit-seconds;
   - the daily scheduled run (`gate.full_every_s`).
3. Take SQ-230's replay as the prediction: a median of 34 s of tests per merge. Read the first seven days of gate
   seconds, from `gate_run` call site `merge_gate`, against it.

## Spend

`seldon dispatch part-complete`: Part A at 182,332 tokens and 748 s wall; Part B at 258,546 tokens and 1,607 s wall.
The estimate was 1.2M. Network: none. Nothing outside this worktree was written apart from the event store's
`part_complete` rows. The return to squiddy is filed from the `## For squiddy` section above, by the dispatcher at
merge (`file_return_at_merge`).
