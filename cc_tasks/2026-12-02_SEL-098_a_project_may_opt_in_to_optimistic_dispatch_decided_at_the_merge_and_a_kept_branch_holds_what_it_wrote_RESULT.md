# RESULT: SEL-098, a project may opt in to optimistic dispatch, decided at the merge, and a kept branch holds what it wrote

**Task:** `f0f8159b`. **From:** factory OODA-173, from SEL-093's RESULT and AD-034 ADDENDUM 22 section 4 item 2.
**Builds:** AD-034-R1 as amended, AD-034-R45, AD-034-R46. **Rules:** nothing new.
**Branch:** `worktree-compressed-percolating-valiant` (commits `8eb3b2ca` Part A, Part B's test commit, the fifo-fake
fix, and this RESULT's commit).

Recall used: seldon:2026-12-01_SEL-093_exclusivity_is_derived_from_measured_write_sets_and_a_precedes_edge_says_its_kind_the_design_from_factory_dn012_RESULT, seldon:AD-034-R45, seldon:AD-034-R46, seldon:AD-037-R9, seldon:AD-038-R45

(R45 and R46 are the specification. AD-037-R9's opt-in record gave the form of R45's record and its reader: the same
records (`qc.parallel_records`), the same reading problems (no baseline, wrong window, undated), and a status line that
the record's statement quotes back. SEL-093's RESULT said a blocked branch's write set is read from its kept tree,
which is SEL-097's `kept_branch_diff`, so the hold reuses that measurer. AD-038-R45 made the controls real dispatcher
passes. AD-034-R1, AD-034-R49 and SEL-054's RESULT were read and did not change the approach.)

## First step

- One addendum exists: ADDENDUM 01 (from SEL-097's RESULT). It amends Part A item 2 (a `writes` edge still holds two
  undeclared tasks apart) and Part B item 1 (measure the kept branch with `seldon/core/edge_writes.py`). Both are
  built as it says.
- I read the following: AD-034 ADDENDUM 22 in full; SEL-093's RESULT; SEL-097's RESULT; AD-037 ADDENDUM 10 (R9's opt-in
  record); the comment above `HEADER_EXCLUSIVE`; `plan_launches`; `_merge` with its `edge_writes_met` block; and
  `edge_writes.py`. I read `docs/evidence/sel093/write_sets.md` through SEL-093's RESULT and ADDENDUM 22's
  section 1, which cite it by section. I did not read it line by line.
- Both premises held at launch: ADDENDUM 22 is on main, and the spend check is the dispatcher's.

## Part A: the opt-in and the launch rule

- **The config.** `seldon/core/optimistic.py` (new) adds `dispatch.concurrency: declared|optimistic`, default
  `declared`. `load_dispatch_config` calls `optimistic.load_settings`.
  - `optimistic` is refused at load unless an accepted record anchored at `AD-034-R45` names the project in its
    scope and meets three conditions:
    - it states the baseline as `seldon dispatch status` prints it, over the last 7 days;
    - its date parses;
    - its statement says `merge=union` (R45's "the project's append-only ledgers merge by union").
  - The refusal names AD-034-R45, the project and the words the record needs. It also names any record anchored
    there that does not count, and says why (for example: "does not state that the project's ledgers merge by union").
  - The records are read where R9's are (`qc.parallel_records`), and only under `optimistic`. A `declared` project
    reads no register at load, and a test pins that.
- **The launch rule.** `parse_concurrency(..., optimistic=True)` treats an absent `Exclusive` as `no` and an absent
  `Touches` as no write set. `static_checks` and `_declared` (the running task's declaration) pass the mode, so the
  planner needs no new branch:
  - two undeclared tasks share nothing and are never held apart;
  - `Exclusive: yes` still runs alone;
  - a declared `Touches` still defers an overlapping declared candidate.

  The `writes`-edge check in `plan_launches` runs before all of these, so it still holds a `writes` pair apart under
  `optimistic` (ADDENDUM 01 section 1). c2 is untouched. Under `optimistic` only, c10 also records
  `concurrency: optimistic`.
- **The comment above `HEADER_EXCLUSIVE`** now carries R1 as amended. The `declared` text is unchanged.
- **Status.** `seldon dispatch status` prints a `concurrency :` line, and `--json` carries the same data under
  `concurrency`.
  - Under `declared` the line is `declared`.
  - Under `optimistic` it shows R45's reading over the last 7 days: the finishes (merged plus merge-blocked, the
    population R9 counts), and how many of them were blocked `rebase_conflict` or `regate_red` on overlapping files.
    A `regate_red` from the round's own evidence gate names no files and is not counted.
  - It also shows the opt-in record's baseline. Once 7 days have passed since the record's date, it says whether the
    share is ABOVE the baseline. If it is, R45 returns the project to `declared`, by the project's own record, as R9's
    rule works.

`check: python -m pytest tests/test_sel098_optimistic_launch.py -q`: 17 passed (99 s, Neo4j live, `-p no:randomly`).

The tests cover:
- the load refusal: with no record, and with each kind of record that does not count;
- that `declared` reads no register at load;
- the reading, its words, and parsing those words back;
- status under both modes;
- the planner, tested directly.

Three planted controls run as real `seldon dispatch once` passes on the parallel scaffold, with a real register
record in the scratch project. A monkeypatch would reach only the test process, but every detached supervisor loads
the config again. The record is written by `tests/sel098_scaffold.py` through `seldon.core.decisions`.

1. **Two undeclared tasks launch together under `optimistic`.** One pass launches both. Each stub waits in a
   rendezvous for the other's start, and both marks read `rendezvous_met`. Both merge, and status prints
   `concurrency  : optimistic (AD-034-R45)`.
2. **The same two under `declared` run one at a time** (`a.end <= b.start`). Their c10 carries no `concurrency` key.
   This is the control's control: the slots and the stub are the same, so what changed is the mode.
3. **Under `optimistic`, `a -writes-> b` still holds them apart**: `b waits (writes_edge) on a` (ADDENDUM 01).

**`declared` plans exactly as today.** `tests/fixtures/dispatch_serial_transcript.txt` is not in this branch's diff,
and `tests/test_dispatch_serial_transcript.py` passed in both full-suite runs.

## Part B: the kept branch's hold (R46)

- **One measurer** (ADDENDUM 01 section 2).
  - `optimistic.held_paths` reads each kept branch with `edge_writes.measured_writes` and takes only the
    `kept_branch_diff` source: the merge-base of the launch base and `refs/heads/<kept>`, then `changed_files`.
  - Union paths are removed by `edge_writes.non_union`. That filter is factored out of `met`, which now uses it too,
    so the hold and the `edge_writes_met` audit cannot disagree about a branch.
  - A kept branch is one whose task's newest `dispatch_finished` did not land (not `merged` or `return_unfiled`) and
    names a branch that still exists. It stops holding when the task lands, when it is ended (`completed`,
    `verified`, `superseded`, `withdrawn` or `rejected`), or when its branch is deleted.
  - A task never waits on itself.
- **The wait.**
  - It sits in `_merge`, at the top of every attempt, before the rebase and outside the lease. Each check reads the
    store again and the holder's graph state again.
  - `KeptHold` waits on the branch's own measured writes (`fork..HEAD`, as the round reads them), re-measuring every
    `dispatch.kept_hold_poll_s`.
  - The `kept_hold_s` bound covers the whole merge. After a lapse, later attempts do not wait again.
  - Main is read after the wait, so a holder that landed in the meantime is rebased over.
- **Config.**
  - `dispatch.kept_hold_s` defaults to 1800. That value is stated in the code as having no measured basis, as R46
    says.
  - `dispatch.kept_hold_poll_s` defaults to 30, also unmeasured.
  - Both are validated at load as positive numbers of seconds.
- **The records** are the ones R46 names.
  - `kept_hold_waited` is written once per holder and per path set: `{task_id, holder, paths, kept_hold_s}`.
  - `kept_hold_lapsed`: `{task_id, kept_hold_s, waited_s, holders, paths}`.
  - The merge record also carries `kept_hold: {waited_s, lapsed, holders, kept_hold_s}`. A wait that ended because
    the holder landed or was ended therefore has its duration on record too, which the first week's measurement of
    `kept_hold_s` needs.
  - Both event types are audit-only in `seldon/core/sync.py`, so replay does not warn on them.
- **The redrive goes first.** Under `optimistic`, `evaluate_queue` passes `optimistic.redrive_first` (the tasks whose
  kept branch holds a path) to `D.fifo(..., first=)`. A candidate in that set is a holder's redrive and is ordered
  first, FIFO among such redrives. The coordination lane still goes first overall: it has its own slots, so it does
  not compete.
- **Under `declared` none of this runs.** `_kept_hold` returns None, `_redrive_first` returns an empty set and reads
  nothing, and `fifo` with an empty `first` orders exactly as before.
- **Desktop commits to main are not held** (ADDENDUM 22 section 5). Only a dispatched task's kept branch holds.

`check: python -m pytest tests/test_sel098_kept_hold.py -q`: 13 passed (102 s, Neo4j live, `-p no:randomly`).

Planted controls (AD-038-R45), real passes:

1. **A merge meeting a held path waits, then proceeds and records the lapse.** Task `k` writes `shared.txt` and `RED`.
   Its merge gate (`test ! -e RED`) blocks it `regate_red` with its branch kept. `m` writes `shared.txt` and `n`
   writes only its own file; both are undeclared and launch together. The records are exact:
   - `kept_hold_waited` = `[{task_id: m, holder: k, paths: ["shared.txt"], kept_hold_s: 3}]`;
   - one `kept_hold_lapsed` with `waited_s >= 3`;
   - `m` merges with `kept_hold.lapsed: true`.
2. **A merge with no common path is not held.** `n`, in the same pass, merges with no `kept_hold` record and no event.
3. **A waiting merge proceeds as soon as the holder ends.** This control uses `kept_hold_s: 120`. Once `m`'s wait is
   on record, the test withdraws `k`. `m` merges with `lapsed: false`, `waited_s` well under 60, and no lapse
   record.
4. **The redrive goes first.** `z` was created before `k`. After `seldon dispatch redrive k`, `--dry-run` plans
   `[k, z]` under `optimistic`. Under `declared` the same queue plans `[z]`: FIFO, and both tasks are exclusive.

The hold and the measurement are also tested without a pass. The wait uses a fake clock: re-measured each poll,
never past `kept_hold_s`, and no second wait after a lapse. A union ledger in common holds nothing. The measurement
runs on real git:
- a kept branch holds its non-union paths;
- an ended holder holds nothing (each ended state);
- a landed holder holds nothing;
- a holder whose branch was deleted holds nothing.

**Red proof.** I replaced the guards in `_kept_hold` and `_redrive_first` with `if True:` (hold and ordering off) and
ran the three real-pass controls. All three failed:
- control 1: `assert [] == [{'holder': ...}]`;
- control 3: "m's merge never met k's held path";
- control 4: `would_launch` began with `z`.

The two files were then restored from the commit (`git checkout --`). Part A's planted control imports
`seldon.core.optimistic`, so on main's code it would be an ImportError, not a red. Part A's red side is the `declared`
control (2), which runs the same tasks on the same scaffold.

## Full suite

`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6` was run in this worktree, with
Neo4j live:

- **Run 1** (Parts A and B committed): 6 failed, 4696 passed, 8 skipped, in 21 min 44 s. All six failures had one
  cause, `TypeError: <lambda>() got an unexpected keyword argument 'first'`, in
  `test_sel075_parallel_ruling.py`, `test_sel086_part_a.py` and `test_sel083_held_reservation_remedy.py`. Their
  fake `D.fifo` was `lambda rows, _lane: rows`, and `evaluate_queue` now passes `first=`. The fakes now take
  `first=()`, which is fifo's real signature. The code was not changed to keep the old call shape.
- **Run 2** (after the fix): **4702 passed, 8 skipped, exit 0**, in 21 min 50 s.

## What was not done (the task's What NOT to do, and scope)

- **No project is opted in.** No R45 record was written, and no `seldon.yaml` sets `concurrency`. The only R45 records
  are in scratch test projects.
- No `dispatch.resources` (AD-034-R49); no change to any `max_parallel`.
- Desktop commits to main are not held.
- c18 (`D.ooda_waits`) still reads `writes` predecessors, as SEL-097 left it (ADDENDUM 01 section 3).

**Known limits:**
- **The `merge=union` condition is a stated fact, not a measured one.** The load checks that the record's statement
  carries `merge=union`; it does not check which files are append-only. That is the project's own measurement (the
  ledger table of `scripts/sel093_write_sets.py`), and its `.gitattributes` is its own (ADDENDUM 22 section 4
  item 3).
- **R45 records have no audit finding.** `qc.parallel_findings` names a malformed R9 record in `seldon verify`; no R45
  analogue was added. A malformed R45 record is named only by the load refusal, which comes when a project sets
  `optimistic`.
- **Under a serial pass the hold can only lapse.** A serial pass already holds the pass lease when it merges in place
  (`lease_cm` is `nullcontext`), and so does `remerge_breaker_green`. While such a merge waits, nothing else can
  merge, so the holder cannot land, and the wait ends only when the holder is ended or `kept_hold_s` runs out. R46 is
  built as ruled, the same in every mode. The case matters only for a project that sets `optimistic` at
  `max_parallel: 1`, where optimism buys nothing.
- **The cost of a check was not measured.** Each check reads the whole event store, and runs one `git merge-base` and
  one `git diff` per kept branch, every `kept_hold_poll_s`, only while a merge waits under `optimistic`. Each status
  view and pass under `optimistic` reads the store once more for the redrive-first set.
- **`kept_hold_s` and `kept_hold_poll_s` are unmeasured defaults.** The first week's `kept_hold_waited`,
  `kept_hold_lapsed` and `merge.kept_hold` records are what measure them.
