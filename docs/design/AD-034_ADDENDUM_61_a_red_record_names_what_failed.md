# AD-034 ADDENDUM 61: a red run recorded through a project's ledger names the test files that failed

**Date:** 2026-12-26. **Status:** Accepted. Written by SEL-325
(`cc_tasks/2026-12-26_SEL-325_a_red_whole_run_recorded_through_a_project_s_ledger_names_the_test_fil.md`), from factory
DIAG-044.
**Amends:** AD-034-R16 (Amendment 61.1: one optional key of `dispatch.gate_record`). No new ruling.
**Reads, does not amend:** AD-034-R39 (a red main and the merges that meet it); AD-034-R37 as amended by Amendment 51.2 (a red
main that names no failed file is answered with a bounded set); AD-034-R38 and R72 (the scheduled run and its record).
**Code:** `seldon/core/gate_record.py` (`parse`, `failed_files`, `resolve_failed`); `seldon/commands/dispatch_gate.py`
(`run_record`); `seldon/commands/dispatch_worktree.py` (`record_pass`, `_gate_by_record`); `seldon/core/gate_plan.py`
(`record_payload`).
**Tests:** `tests/test_a_red_record_run_names_its_failed_files.py`.
**Evidence:** `docs/evidence/red_record_names_failed_files/replay.md`.

## 1. What was wrong

On 2026-12-26 squiddy's whole run failed one test of 4,788. squiddy's ledger line named it. seldon read two fields of that
line, the commit and the pass flag, and recorded `failed_files: []`. So every merge gate said that main was red and "named no
failed file", and a diagnosis had to open the ledger by hand to learn which test it was.

## 2. Prior art

### Internal

- `gate_plan.parse_output`: a pytest gate's failed files, from pytest's own short summary lines. *Followed:* the same lines,
  and only `.py` files, now also where a ledger holds them.
- `commit_field` and `pass_field` (R16): the project says where its ledger keeps a thing, and seldon guesses nothing.
  *Followed.*
- saved receipt: 065837fde6d83761

### External

The task's Network line is `none`; nothing was fetched, and nothing new is designed. ADDENDUM 32's reading of Memon et al. 2017
(`memon2017tap`) stands for the schedule this feeds.

- saved receipt: e52b5116985f4d02

  By the lines the search printed, no row is about how a run's record names its failures.

## 3. The ruling, as amended

<a id="AD-034-R16-SEL-325"></a>Amendment 61.1, of AD-034-R16: The declaration may also name `failed_field`, where a line that is not a pass lists what failed. Each entry is a test file or a pytest summary line. Its path is taken as written when that is a `.py` file of the tree, else by its longest tail that is one. The scheduled run's record and the merge round's record both put those files in `failed_files`. They also carry `failed_reading`: the field, each entry that is no test file of the tree as it was written, and, when no file was named, the reason in words. A project that does not declare the key is gated as before, and its red record says that the key is not declared.

## 4. What follows from it

- **An entry that is no test file stays out of `failed_files`.** squiddy's lines also hold "ENVIRONMENT CHANGED during the
  run", which names no test. In `failed_files` it would make R39 run a list that holds nothing runnable, in place of the
  bounded set. In `failed_reading.unresolved` it is kept and the bounded set stands.
- **What a red main does to a merge is unchanged.** R39 already ran a red run's named files. It now has names to run.
- **Everything else that reads `failed_files` reads these too:** the class of a red merge (R42), the files the last gate failed
  (R31), and which change a budgeted gate let through (R58). Each did so already for a project gated by pytest.
- **Under `branch_line: discard`** no ledger keeps the branch's line, so the names are kept in its `gate_recorded` event.
- **A release older than this one refuses the key** as unknown, so a project declares it only once its dispatcher runs a
  release that holds it.

## 5. What to watch

Red scheduled runs with a failing ledger line and an empty `failed_files`, from `gate_run` events (`call_site: scheduled`,
`outcome: fail`). squiddy's store holds three, all on 2026-12-26. Expected 0 once squiddy declares the key, save for a line that
names no test; `failed_reading.reason` tells the two apart.
