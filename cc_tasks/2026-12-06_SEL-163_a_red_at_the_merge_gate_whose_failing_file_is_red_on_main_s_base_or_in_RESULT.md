# RESULT: SEL-163, a red at the merge gate is classed from the records, and R42 re-gates the kept branch by code once main is green

Task `c6a5772e`. Answers filings `a3998de4` (factory DIAG-001) and `3d50239c` (factory OODA-321, CTAI-078). Ruled in AD-034
ADDENDUM 38 (Amendment 38.1 of AD-034-R42), register amend record pending on the branch
(`docs/decisions/register/pending/00001_a2d9e99e56fb23c0_seldon-ad-034-r42_amend.yaml`).

Recall used: seldon:AD-034-R42

(AD-034-R42's record said "ruled, not built" and named its input, `merge.main_red`. Reading where that is written
showed it is never written on a block. That finding made this task build both readings, not just R42's trigger.)

## Step 1: what a red recorded, and what R42 read

`docs/evidence/red_shared_with_main/observed.md`. Before this change, a `regate_red` block recorded the gate's outcome
and its `gate_run` id. It did not record the failed files, the base, what the branch changed, `main_red`, or any class.
No code read R42. As ruled it could not have fired:
- `merge.main_red` was written only on a merged finish;
- `main_red` needs a red scheduled run;
- a scheduled run is due only where slices are declared (`gate_plan.py:437` on main).

## What changed

- **`gate_plan.red_class`** classes a red when it blocks, from the records alone:
  - `branch`: a failed test file is one the branch changed;
  - `main`: every failed file failed somewhere else first. That can be a recorded run on the base, the red scheduled
    run R39's closure holds, or another task's gate inside `dispatch.red_shared_window_s` (default 86,400 s);
  - `unshared`: failed files are named, none is the branch's, and not every one is named elsewhere;
  - `unclassed`: the gate named no failed file.
- **The block records** `merge.base`, `merge.red_class`, `merge.gate.failed_files`, and `merge.main_red` when the class
  is main's. Both `regate_red` sites in `_merge` do this. The merge_blocked Issue's description states the class and
  why (filing `a3998de4` ask 1: "say in the block reason and the Issue which it is").
- **`gate_plan.r42_due`** reads "main is green" without a schedule. Main is green when, after the block, a full gate
  passed at any call site (or a finish landed on one) on a commit that holds the block's base and is on main, and no
  red scheduled run holds the closure. It is due for `main` and `unshared` blocks, at most once per task.
- **`dispatch_worktree.regate_main_red`** runs in the pass's housekeeping step, beside `regate`. For each due task it:
  1. writes one `dispatch_main_red_regated` record (the block it answers, the green reading, why);
  2. walks the task `blocked -> in_progress`;
  3. hands the kept branch to `_merge`. That merge goes through every rule as usual, and it merges only on a gate that
     round runs (`gate_plan.R42_FINISH_KEY`): a pass of the old tree, or the session's checks, are not evidence for it.
- **Why `unshared` is re-gated too.** CTAI-078's red is `unshared`: no other gate had failed `test_ctai009.py`, and no
  run on its base is on record. Classing only `main` would have left the filing's own test case waiting for a hand.
  This is factory's first shape in `3d50239c`. The record supports it: 14 of 17 unshared blocks merged on their next
  round.
- **Files.** Outside `Touches`: `seldon/commands/dispatch_worktree.py` (the merge round, the re-gate step and the Issue
  text are there) and `seldon/commands/dispatch.py` (one entry in `_breaker_and_stale`'s steps). The merge record will
  list them as `undeclared_writes`. `seldon/core/dispatch.py` holds only the new default.

## Tests

`tests/test_a_red_shared_with_main_is_mains_and_regates_by_code.py`: 18 tests. 12 read planted events; 6 drive the
dispatcher on a scaffold project with no slices (CTAI-078's shape: a gate command that prints pytest's summary and
fails `tests/test_broken.py` while it says RED).
- **Red first:** collection failed with `AttributeError: module 'seldon.core.gate_plan' has no attribute 'RED_MAIN'`
  before any code was written.
- **Each of the task's five cases:**
  - another task's red inside the window is `main` and names that task: the pure test and the dispatcher test;
  - a red run on the base is `main`;
  - no slices, a later full pass at any call site redrives once, and the branch merges on the round's own gate:
    two dispatcher tests, one shared (`main`) and one CTAI-078-shaped (`unshared`);
  - a red on a file the branch changed is `branch` and is not redriven;
  - red again after the redrive is not redriven a second time: the pure test, and the dispatcher test with two green
    readings.
- **Acceptance checks:**
  - `test -f docs/evidence/red_shared_with_main/replay.md`: exit 0.
  - `python -m pytest tests/test_a_red_shared_with_main_is_mains_and_regates_by_code.py -q`: 18 passed in 68.49 s,
    with Neo4j through dotenv and `PYTHONPATH` at the worktree.
- **Seams this touches:** 17 existing files covering the merge round, the scheduled gate, the gate call sites, merge
  decisions, deferred full tier, concurrency, gate records, landing, own-code merges, Issues, the release pass and R39/R41.
  On the first build: 298 passed in 125 s (exit 0). On the final build, with this file's 18 added: 300 passed in
  140.78 s (exit 0), `-n 6`, Neo4j through dotenv.
- **Not run:** the whole suite, as the standards direct.

## Step 4: the replay

`docs/evidence/red_shared_with_main/replay.md`. It covers the nine repositories DIAG-001 read, classing each block
from the records before it.

| | DIAG-001's 14 days (to 12-02 11:43Z) | after-action window (12-01 to 12-06 07:00Z) | both, each block once |
|---|---|---|---|
| `regate_red` blocks | 22 | 26 | 43 |
| classed main's | 6 | 10 | 15 |
| classed unshared | 9 | 10 | 17 |
| classed the branch's / unclassed / no gate record | 0 / 2 / 5 | 2 / 4 / 0 | 2 / 4 / 5 |
| re-gated by R42 as amended | 15 | 20 | 32 |
| hours from the green reading to the next act (what the redrive would have cut, if green) | 21.5 | 61.9 (51.9 outside the operator's stop) | 71.4 (61.4) |
| next round of the re-gated, as it happened | merged 10, red again 4, none 1 | merged 19, none 1 | |

- CTAI-078 alone: green at 03:13Z, redriven by hand at 18:32Z, so **15.3 h**.
- In DIAG-001's window a hand redrove every main's block before main was green, so the hours cut there are 0 and the
  saving is the 15 redrives themselves.
- Across both windows, for 21 of the 32 the next act (a hand's: cc 25, desktop 3, human 4 of the 32 next acts) came
  before main was green, so it acted on a main that was still red.
- **N4** (the report's red whole-suite gates sharing a file with another task's red within 24 h either side):
  - after-action window: 16 of 31 red, of 325 whole-suite gates;
  - the new reading, which uses only earlier reds and an unchanged failed file, classes 10 main's (all inside N4's
    16) and 2 the branch's;
  - the report's "19 of 321" is ISO week 49 in four repositories, a different population.

## Stop condition: no run on main's base inside the round

Running the failed files on main's base inside the merge round was not built. A whole-suite gate costs 25 to 69
minutes on a one-slot queue; a run of only the failed files would need a new runner mode the gate does not have. The
class reads a base run only when one is already on record. None of the nine stores holds a run on any block's base, so
every main's class in the replay came from another task's red. **Proposed task (not filed):** when the merge gate is
red, run its failed test files alone on main's base and record that run as a `gate_run` on the base, which
`red_class`'s base reading then classes (filing `a3998de4` ask 1's measured reading). Number to watch: `unshared`
blocks that a base run would class main's.

## Returns (AD-036-R16)

- **`a3998de4`** (factory DIAG-001: a red merge gate is retried without being classed).
  - Ask 1 is answered by code. The class is recorded on the block and stated in the Issue. The base run it asks for is
    the stop condition above, proposed and not built.
  - Ask 2 is answered by the rule. A redrive happens only once main is green on a commit after the red, so it is not a
    second draw, and it happens once; red again is a park.
  - Asks 3 to 5 are not this task's. Ask 5 was SEL-102's (the gate-command repair landed). Ask 3 matches SEL-132's
    rule: a Stop gate that deferred its full tier is not merge evidence, and the round runs the full gate. Ask 4 (a
    pass that survives the commits its checks make) is not answered here; factory refiles it if it still stands.
  - Route: built (AD-034 ADDENDUM 38).
- **`3d50239c`** (factory OODA-321: R42 never redrives in a project with no slices).
  - Answered by code, the filing's first shape: a later passing full gate at any call site, on a main holding the red's
    base, is "main is green". CTAI-078's record is the test case, and it is redriven in the replay (15.3 h).
  - The second shape (make the scheduled run due without slices) was not taken. R38 is unchanged.
  - Route: built (AD-034 ADDENDUM 38).

## For factory

Both filings are answered once the dispatcher merges this branch. After that, in every repository on seldon's
promoted release:

1. **The check-in template stops redriving main-red re-gates by hand.** A `merge_blocked` `regate_red` finish now
   carries `merge.red_class.class`:
   - `main` or `unshared`: the pass re-gates the kept branch by itself once main is green, and says so in a
     `dispatch_main_red_regated` record. A check-in reads that record and does not redrive. Before main is green, a
     hand redrive acts on a red main; in the replay, 21 of 32 next acts came before main was green.
   - `branch`: the red is the change's; it is the session's work to fix, as before.
   - `unclassed`: the gate named no failed file (a timeout, a gate that ran no test). It waits for a person, as before.
   - a second `regate_red` after a `dispatch_main_red_regated` record: a park (F-027 item 2), for a person.
2. **The age watch and the failure-class register** may key `kind:merge_blocked:regate_red` episodes by
   `merge.red_class.class`. `main` and `unshared` episodes end by code; only `branch`, `unclassed` and the
   red-twice parks should reach a hand.
3. **No configuration change is needed.** `dispatch.red_shared_window_s` defaults to 86,400 s. A repository may set
   it in its `seldon.yaml`.
4. **To check the merged code**, not a commit sha: `grep -q "def regate_main_red" ../seldon/seldon/commands/dispatch_worktree.py`.

## Spend

Estimate 0.8M tokens. Actual at Part A's `part_complete`: 270,877 tokens and 1,402 s of wall time, 0.34 of the
estimate.
