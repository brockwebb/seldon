# Adversarial review: part_2.diff

**Snapshot and method**
- Reviewed at `1d26a435`. The suite and lint were not run, by instruction. Evidence marked "probe" is a small read-only script I ran against the snapshot's own modules.
- I read the diff, `CLAUDE.md`, `README.md`, `~/GitHub/CLAUDE.md` and AD-034 ADDENDA 32, 33 (the first part), 34 and 40. I did not open AD-020 or the other design notes, so invariants stated only there are unchecked.
- `seldon.yaml` declares every feature below.
- At this commit the reach table is stale (L1-1), so any change planned from the table gets a full gate. That currently masks L2-1, L2-2, L4-1 and L5-1. They take effect again at the next re-record.

## Removed or changed guards

| Line changed | What it guarded | What guards it now |
|---|---|---|
| `COVERAGE_MAPS = ("none",)` and its check | Only `none` was accepted as a coverage map | `seldon/core/gate_plan.py:227` calls `gate_reach.load_map_config`, which refuses unknown and missing keys |
| `if not gate_command` in `load_gate_config` | Slices need a full tier | `seldon/core/gate_plan.py:242`, relaxed when `record_full` is true. `seldon/commands/dispatch_gate.py:419-422` refuses a missing full tier at run time |
| `outcome != "merged"` in `_merged_on_full_pass` and `merged_after` | Only merged finishes counted as landings | `seldon/core/gate_plan.py:392` and `:434`, widened on purpose to `stations.finish_landed` |
| `runs()` returned every `gate_run` | Not a guard. It now hides `red_alone` records | `seldon/core/gate_plan.py:340`. `gate_budget` bypasses it (L2-5) |
| An unmatched path made the plan full | Unknown code ran the whole suite | With a table named, the table plans the path. Only `forced`, `full_paths`, `conftest.py`, gate configuration, a new top-level entry or an untrusted table still force full. The holes are L2-1, L2-2 and L4-1 |
| A deleted test file "needs nothing run" | Nothing | `_deleted_tests` now selects its readers and importers |
| `resolve_cli_actor` derived the actor only from Claude Code markers | The environment could not supply an arbitrary actor name | Nothing (L3-1) |
| `parse_used(value, handed)` in `recall_audit.py` | A `Recall used:` line could name only listed ids | `seldon/core/recall.py:1214`. It also admits ids recorded as pushed to that task, and still refuses others |

`seldon/commands/dispatch_lane.py:107` adds a guard and removes none.

## Lens 1: Scope and invariants

**L1-1**
- Severity: major
- Location: `seldon/core/gate_reach.py:297`
- Evidence: ADDENDUM 32 says "a changed instrument makes the table stale". `load` checks ancestry, age and `copies`, and never compares `table.recorder` with `recorder_version()`. Probe on the tracked table:
```
table.recorder edc2b555eda8   recorder_version() 43dbc503340d
load(): ['coverage_map_stale: ... 571609 s before the fork 1d26a4350e; max_age_s is 172800']
```
- Why it matters: the table in the tree was made by a different recorder, and the planner reports only its age. The `forced` globs cover the branch that changes the recorder. After that branch merges, the old table is trusted until the next re-record. `carry_forward` (`seldon/core/gate_reach.py:1186`) already refuses the same mismatch.
- Fix: in `load`, append `coverage_map_stale: recorded by <x>, this recorder is <y>` when they differ. Have `reach_age` treat it as untrusted, so the scheduled run comes due.

**L1-2**
- Severity: minor
- Location: `seldon/core/sync.py:83`
- Evidence: the comment above the set says audit-only types are listed so that replay warnings stay meaningful. Probe of membership:
```
gate_run False            gate_red_flake False
gate_budget_escape False  gate_budget_reading False
gate_reach_recorded False dispatch_main_red_regated False
```
- Why it matters: each such event reaches `logger.warning("Unknown event_type ...")` at `seldon/core/sync.py:234` on every replay. That is the noise the set exists to prevent. This diff edits the set and adds four of these types without listing them.
- Fix: add the six types. Add a test that every event type constant the package emits is either projected or listed.

**Invariants with an enforcing line**
- An alone run is not merge evidence: `seldon/core/gate_plan.py:340`.
- A budget needs a table, and a table needs slices: `load_gate_config`, just after `seldon/core/gate_plan.py:231`.
- R42 re-gates a task once: `r42_due`, `seldon/core/gate_plan.py:595`.
- A red scheduled run writes no table: the `if result["ok"]` test in `run_scheduled`, `seldon/commands/dispatch_gate.py`.

## Lens 2: Correctness

**L2-1**
- Severity: major
- Location: `seldon/core/gate_reach.py:443`
- Evidence: `if not text or text.startswith("#"): skipped += 1; continue` tests the raw line, so a line inside a multi-line string counts as a comment. Probe, using the real table on a clone:
```
go.py, "### If You Are a CC Session (Claude Code)" -> "### CC"
    tests selected: 0, by: [], skipped: 2
go.py, a non-heading line of the same string
    tests selected: 69, by: ['names']
```
- Why it matters: changing a Markdown heading in the role contract that `seldon go` prints selects no test. With no other path selecting one, the scoped gate passes at once as `reach_none`. The generated hook scripts (`seldon/core/hooks.py:115-118`, `:134-136`, `:152-154`) have the same exposure. Blank lines inside strings are also skipped.
- Fix: decide "comment or blank" with `tokenize` (COMMENT and NL tokens), never by prefix. Treat a line inside a string token as code. Add the failing test first.

**L2-2**
- Severity: minor
- Location: `seldon/core/gate_reach.py:407`
- Evidence: probe of `module_names`:
```
REG["f"] = f              -> (set(), False)
os.environ["X"] = "1"     -> (set(), False)
if True:\n    print("x")  -> (set(), False)   # the print line
```
- Why it matters: these statements have import-time effects but bind no name. Such a change selects only the cheapest importer. The rule says a side effect selects every importer. My scan found no module-level subscript or attribute assignment in `seldon/` today, but it did find module-level `if` and `try` blocks.
- Fix: return `side_effect=True` when an assignment target is a Subscript or Attribute, or when a compound statement's changed line is a bare expression.

**L2-3**
- Severity: major
- Location: `seldon/core/gate_budget.py:206`
- Evidence: `if q.get("tier") == "full": full = at ...` ignores the outcome and `tests_run`. Probe, with a budget that binds:
```
no record                              left_out: []
full gate, timeout, tests_run None     left_out: [test_a.py, test_b.py]
full gate, failed, tests_run None      left_out: [test_a.py, test_b.py]
```
- Why it matters: a full gate killed at its deadline, or one that crashed at pytest start-up, marks every test file as executed within `We`. This turns off Elbaum's "not executed" rule when the evidence is weakest. The comments in `seldon.yaml` record both events: a gate killed at 73%, and every gate stopped at start-up by a plugin error. Scoped gates have the same flaw at `:209`.
- Fix: count a gate as having run its files only when it was not timed out and `tests_run` is a positive number. Better, read the files from the per-test record.

**L2-4**
- Severity: major
- Location: `seldon/core/gate_budget.py:386`
- Evidence: `escapes` charges any budgeted gate of a landed branch, even when a later gate of that branch ran the file. Probe:
```
g1 stop_gate, scoped, left_out [test_a.py]
g2 regate, full, pass
f  merged
s  scheduled, red on test_a.py
-> [('tests/test_a.py', 'g1', True)]     # attributed: True
```
- Why it matters: the change ran the file before merge and passed, yet it is recorded as the sole culprit. `run_scheduled` puts that name in the `main_red` notification and Issue, and `escape_counts` counts it.
- Fix: for each branch, use only the gate that was the merge evidence for the landing finish. At minimum, drop a charge when a later gate of the branch, before the landing, was full or listed the file. Add this case to the escape tests.

**L2-5**
- Severity: minor
- Location: `seldon/core/gate_budget.py:238`
- Evidence: `seldon/core/gate_plan.py:727` says the call site "is what keeps it from every reader of gate records". `history` and `_wall_per_test_second` read raw `gate_run` events. Probe:
```
_wall_per_test_second: 0.2 with one regate record
                       2.0 after two red_alone records are added
```
- Why it matters: alone runs of a few files are mostly start-up cost, so they skew the predicted gate time that R59's monitor charts. They also count as "ran" for `We`.
- Fix: iterate over `gate_plan.runs(events)` in both functions, or exclude `red_alone`. Decide separately whether alone failures should feed `Wf`.

**L2-6**
- Severity: minor
- Location: `seldon/core/gate_budget.py:496`
- Evidence: `got = _xmr(gate_s[-hyp["after_merges"]:])`. `seldon.yaml:391` and ADDENDUM 34 section 7 say the comparison is over the first 20 budgeted merges. Probe with 20 gates of 10 s followed by 10 gates of 1,000 s: mean 505.0, `centre_inside_predicted_limits: False`.
- Why it matters: the pre-stated experiment becomes a rolling window whose verdict changes after the fact. `_per_change` also counts unmerged and failed gates, including `cli` runs, as merges.
- Fix: take the first `after_merges` landed changes since the budget's current value was set, and freeze the result.

**L2-7**
- Severity: minor
- Location: `seldon/core/gate_reach.py:425`
- Evidence: `diff = WT.git(...).stdout` ignores the return code. Probe with a fork git cannot resolve: `{'quals': set(), 'names': set(), 'side_effect': False, 'skipped': 0}`. An untracked new `.py` file gives the same empty result.
- Why it matters: a git failure reads as "nothing changed", which selects nothing. `~/GitHub/CLAUDE.md` section 4 forbids silent failure.
- Fix: raise on a non-zero return code, and let `plan` turn it into a full plan. For an untracked file, treat every line as added.

**L2-8**
- Severity: minor
- Location: `seldon/core/gate_plan.py:715`
- Evidence: a failed file that the tip's alone run does not name becomes `flake`, even if pytest never ran it. Without xdist, a collection error in one file stops the whole run. I confirmed this on a two-file sample: `Interrupted: 1 error during collection`, and only the first file was named. `alone_class` on that shape gave `test_a.py: main, test_b.py: flake`.
- Why it matters: a real red can be recorded as a flake and hidden behind a `main` class. seldon's own command uses `-n 4`, and an xdist run of the same sample did run both files. The exposure is therefore a project whose `test_command` has no `-n` and differs from its full gate command.
- Fix: call a file a flake only when the per-test record shows it ran and passed. Otherwise give it no reading.

## Lens 3: Security and egress

**L3-1**
- Severity: minor
- Location: `seldon/config.py:147`
- Evidence: `bound = os.environ.get(ACTOR_ENV, "").strip(); if bound: return bound`. Any string is accepted. `_run` in `seldon/commands/dispatch.py` strips API keys, tokens and `.env` names from a dispatched session's environment, but it does not strip `SELDON_ACTOR`.
- Why it matters: a hand-run pass started from a process that sets the variable passes that identity to every session it launches. Those sessions then stamp the coordinator's name on their writes. Setting `SELDON_ACTOR=dispatcher` also makes a manual redrive read as automatic (`seldon/core/redrive.py:163`) and drops it from the operator-redrive count (`seldon/core/toil.py:119`). README guarantees that every mutation is traceable to who wrote it.
- Fix: strip `SELDON_ACTOR` in `_run` unless `extra_env` sets it. Refuse the reserved names (`dispatcher`, `desktop`, `human`) from the environment.

I found no new network call in the diff. The gate and recorder commands run through a shell, but they come from tracked configuration. Test paths are quoted before substitution.

## Lens 4: Tests

**L4-1**
- Severity: major
- Location: `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py:398`
- Evidence: the completeness check for `source_readers` searches only for `inspect\.getsource\(`. Several tests read package source through `read_text` or `rglob` and are not declared for it. Examples are `tests/test_sel081_store_lock_and_reconcile.py:336`, `tests/test_sel077_part_b.py:40`, `tests/test_sel114_release_pin.py:334`, `tests/test_sel170_no_session_is_stopped_for_spend.py:218` and `tests/test_sel033_register_warning.py:201`. `tests/test_sel101_part_a.py:200` scans the whole package but is declared for one file. Probe, adding an unused import inside `gate_budget._order`:
```
2 tests selected
test_sel081 (pyflakes over seldon/): False
test_sel077_part_b:                  False
```
- Why it matters: the pyflakes gate README names does not run for most code changes. In the table, 503 of 3,252 `seldon/` functions select it. The recorder drops `.py` reads (`seldon/core/gate_reach.py:867`), so this list is the only cover, and its guard passes while the list is incomplete.
- Fix: declare the scanners with `seldon/**/*.py`. Widen the check to any test that reads `.py` files under a code root. The root-cause fix is in L7-1.

**L4-2**
- Severity: minor
- Location: `tests/test_sel083_held_reservation_remedy.py`
- Evidence: this is the only test file that names `launch_beside`, and it contains no `usage_limit` text.
- Why it matters: I found no test for the new hold at `seldon/commands/dispatch_lane.py:107`. Removing it would probably go unnoticed.
- Fix: add a test in which a held limit makes `launch_beside` return `USAGE_LIMIT_DETAIL` and launch nothing.

**L4-3**
- Severity: note
- Location: `tests/test_sel174_the_merge_gate_runs_a_budgeted_share.py:316`
- Evidence: each branch in the escape test has a single gate. By test name, none of the budget tests covers a timed-out full gate or a `red_alone` record.
- Why it matters: L2-3, L2-4 and L2-5 all pass the present suite.
- Fix: add those three histories as fixtures.

## Lens 5: Provenance and evidence

**L5-1**
- Severity: major
- Location: `seldon/core/gate_reach.py:1235`
- Evidence: `table_from_checkpoint` refuses `error`, `hook_errors` and `no_coverage`. It ignores `reads_log: False`, `n_proc: 0` and `<unreadable>` coverage data, which the `.endswith(".py")` filter at `:1241` then drops. Probe with hand-made rows:
```
test_a: exit 0, reads_log False, n_proc 0       -> accepted, reach {} reads []
test_b: reach {"<unreadable>": [...], x.py: f}  -> accepted, marker dropped
```
- Why it matters: the docstring says a table with a hole "would say a test reaches nothing", and these rows are such holes. If a unit's command clears `PYTHONPATH` or runs Python isolated, the hook never loads and the unit looks clean. The tracked table has no empty row today.
- Fix: refuse a row with `reads_log` false, `n_proc` 0 or an `<unreadable>` entry, and name the unit. A killed child can leave torn data in normal use, so retry that case first.

**L5-2**
- Severity: minor
- Location: `seldon/core/gate_reach.py:830`
- Evidence: `drift_files` records primary-checkout files whose bytes differ from the recorded tree. A search of `seldon/` and `tests/` found no reader outside `gate_reach.py`. Lines from those files are still mapped with the recorded tree's function spans at `:835`.
- Why it matters: executed lines can be credited to the wrong function, and the evidence of it stays in ignored scratch.
- Fix: carry the count into `gate_reach_recorded`. For a drifted file, map lines with the measured file's own source or refuse the row.

**L5-3**
- Severity: note
- Location: `seldon/core/gate_reach.py:1147`
- Evidence: a unit whose tests still fail keeps a row known to be short. It is named in the `gate_reach_recorded` event but not in the table, and the planner cannot see it.
- Why it matters: the planner under-selects for that unit with no sign in the plan.
- Fix: write a `partial` flag on the row, and always run a partial unit, as `not_in_table` files are run.

## Lens 6: Adopter readiness

**L6-1**
- Severity: major
- Location: `pyproject.toml:23`
- Evidence: `README.md:23` says the `dev` extras carry what the test suite needs. They do not list `coverage`. `gate_reach.record` stops with `coverage_unavailable` when it is missing, and the recorder tests call it.
- Why it matters: on a clean install the recorder tests should fail, and R38's re-record cannot run. The hook's docstring also says the `patch` setting needs coverage.py 7.10 or later, but `coverage_probe` (`seldon/core/gate_reach.py:917`) checks only that the import works. An older version could therefore under-measure child processes.
- Fix: add `coverage>=7.10` to `dev`, name it in README, and have the probe check the version.

**L6-2**
- Severity: note
- Location: `README.md:123`
- Evidence: README's Current State describes the gate only as "runs the project's gate". It does not mention scoped plans, the reach table, the budget or `seldon gate`.
- Why it matters: a new user cannot tell that a green merge may have run a small share of the suite.
- Fix: add two sentences and point to ADDENDA 32 and 34.

## Lens 7: Brittleness

**L7-1**
- Severity: major
- Location: `seldon.yaml:446`
- Evidence: `source_readers` has grown one entry per incident (comments at lines 457, 459, 461, 464 and 466), and `must_run` was added after two escapes. The guard for the list is itself a text pattern (L4-1).
- Why it matters: the root cause is that the recorder cannot tell a test reading source as data from an import opening the same file, so it discards both. Hand-kept lists stand in for the missing measurement.
- Fix: record `.py` opens that do not come from the import system, by checking the calling frame for `importlib` in the hook. This is Ekstazi's file-dependency record, which the module already cites. Keep the declared list only for what the hook still cannot see.

**L7-2**
- Severity: note
- Location: `seldon/core/gate_budget.py:197`
- Evidence: `gate_plan.runs`, `gate_budget.history` and `gate_budget._wall_per_test_second` each decide separately which `gate_run` records count.
- Why it matters: each new call site has to be excluded in every reader by hand. L2-3 and L2-5 are the result.
- Fix: one typed accessor that returns "gates that ran these files", used by every reader.

## Lens 8: Configuration keys

I searched `seldon/` for the name of every key in `seldon.yaml`. The only names absent from code are test-file paths used as mapping keys. A name match is weak proof of use, so I traced only the gate keys this diff adds.

**L8-1**
- Severity: minor
- Location: `seldon.yaml:400`
- Evidence: `gate_s_centre: 213` is validated and echoed into the reading. The comparison at `seldon/core/gate_budget.py:498` uses only `gate_s_lnpl` and `gate_s_unpl`.
- Why it matters: the predicted centre is never tested, so a mean of 440 s would count as agreeing with a prediction of 213 s.
- Fix: record the difference between the actual and predicted centre, or drop the key.

**L8-2**
- Severity: note
- Location: `seldon.yaml:410`
- Evidence: `must_run.<test>.record` is required and checked to be a non-empty string. Nothing reads it afterwards.
- Why it matters: it is documentation in the form of a setting, and a wrong path there is never noticed.
- Fix: say so in `load_config`'s docstring, or split out a path field and check that it exists.

## Synthesis

**Executive summary**
1. The change replaces "unknown code runs everything" with measured selection, a budget and red classification.
2. Its load-time configuration checks are strict, and I found no removed guard on merge evidence.
3. The weakness is false negatives: several paths select too few tests and report a clean pass.
4. Editing a `#` line inside a string selects no test at all (L2-1).
5. Tests that scan package source, including the pyflakes gate, are mostly not selected (L4-1).
6. A timed-out or crashed full gate counts as having run every test (L2-3).
7. The escape sensor can blame a change that did run the failing file (L2-4).
8. The table builder accepts rows from units the recorder never observed (L5-1).
9. The tracked table is 6.6 days old against a two-day limit and came from an older recorder. Only its age is reported (L1-1).
10. The recorder's `coverage` dependency is undeclared (L6-1).

**Fix first**
1. L4-1, with L7-1 as its root cause: source-reading tests are not selected.
2. L2-1: string content is treated as comments.
3. L2-3: gates that ran nothing satisfy the execution window.

Fix these before the next successful re-record, because the stale table is what hides the first two today.

**What the suite should add**
- A changed `#` line and a changed blank line inside a multi-line string.
- An unused import in an arbitrary module, asserting that the pyflakes test is selected.
- Budget histories holding a timed-out full gate, a crashed full gate and a `red_alone` record.
- An escape case where a later gate of the same branch ran the file.
- Checkpoint rows with `reads_log: False`, `n_proc: 0` and `<unreadable>`.
- A table made by another recorder version.
- A held usage limit in `launch_beside`.
- Every emitted event type is either projected or listed as audit-only.

**Verdict**

In the files reviewed, the repository only partly does what its governing notes claim. The rule that a merge needs a passing gate on its own tip holds in the code I read, and refusals generally name their cause. ADDENDUM 32's claim that a code change runs the tests that reach it does not hold for string content or for tests that read source as text. Its claim that a changed instrument makes the table stale is not enforced. README's auditability guarantee is weakened by an actor name any process can set and by an escape record that can name the wrong change. The scheduled full suite on main remains the real safety net. Until the three first fixes land, a green scoped gate should be read as partial evidence.
