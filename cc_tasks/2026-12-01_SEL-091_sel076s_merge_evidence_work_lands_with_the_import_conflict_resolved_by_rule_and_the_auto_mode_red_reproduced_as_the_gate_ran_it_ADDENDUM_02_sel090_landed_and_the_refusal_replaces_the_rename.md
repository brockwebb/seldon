# ADDENDUM 02 to 2026-12-01_SEL-091_sel076s_merge_evidence_work_lands_with_the_import_conflict_resolved_by_rule_and_the_auto_mode_red_reproduced_as_the_gate_ran_it: SEL-090 landed linearly, and its reading replaces the shared-name experiment with the pass's own refusal

**Author:** OODA knowledge source on 9b6db42b (AD-038-R16)

This addendum is based on SEL-090's RESULT
(`cc_tasks/2026-12-01_SEL-090_sel076s_merge_evidence_work_lands_from_its_kept_branch_with_the_one_conflict_sel076r_found_resolved_as_it_found_RESULT.md`)
and on main as it stood when this addendum was written.

## What SEL-090's RESULT changed

1. **SEL-076's work is on main.** ADDENDUM 01 step 3 told you to check for it. It landed as linear commits, so there
   is **no merge commit**. ADDENDUM 01 step 4 compares main "before SEL-090's merge commit and after it". Use these
   commits instead:
   - **before:** `fa73ae50`. This is the parent of `7cfb3a5a`, the first SEL-076 commit on main.
   - **after:** `ca1abae5`. This is SEL-090's RESULT commit.

   The hashes in SEL-090's RESULT (`b8f21c71` to `fcb9ba80`, `e9445a6d`) are its branch's hashes. They are not
   main's. Check both boundaries with `git merge-base --is-ancestor` before you use them.
2. **The addendum number is now 21.** SEL-076's AD-034 addendum is now **ADDENDUM 21**, not 19 (main took 19 and
   20). Cite 21 wherever this task names it.
3. **Supersession, for ADDENDUM 01 step 5.** SEL-090's RESULT says that once SEL-090 merges, it supersedes SEL-076
   (`68107b7d`) and SEL-076R. Read the graph and record what it actually shows. Do not take this sentence as the
   answer.
4. **SEL-090 already read the code, and that reading weakens step 4's hypothesis.** SEL-090 checked these facts,
   and this OODA confirmed each one on main:
   - `tests/dispatch_scaffold.py` `register()` runs `MATCH (t:ResearchTask {name: $n}) DETACH DELETE t` before it
     creates the task (SEL-043 ADDENDUM 01).
   - The test database is per pytest PID and per xdist worker (`tests/testdb.py`, `seldon-test-p<pid>-<worker>`).
   - Lines 76 and 102 of `tests/test_friction002_auto_mode.py` index `[-1]` of the test's own
     `tmp_path` event store. An IndexError there means that pass of `dispatch once` launched nothing and still
     exited 0.

   So "a leftover `"a"` on the same worker" is close to ruled out by construction. Renaming the task from `"a"`, as
   step 4 suggests, would most likely leave the red unchanged and prove nothing.

## What changes in this task

1. **Part A step 4, replaced.** Do not use the rename as the one-change experiment.
   - In a local, uncommitted diagnostic, make each of the two tests show what the pass did when it launched
     nothing. Record `res.output` and the pass's refusal or selection events from the test's event store. Those are
     the events that come before `dispatch_launched`, such as a launch gate, a reservation, `source_file_missing` or a
     lease.
   - Then run step 3's seeded `-n 6` runs with that diagnostic in place.
   - Write the named refusal in the RESULT's first lines. Say whether a real dispatcher meets it under host load, or
     only the test.
   - If a red reproduces and its refusal is a shared-name one after all, say so. That finding outranks this
     addendum.
2. **Part B step 1.** Fix the cause that step 4's refusal names. A diagnostic that only prints is not the fix. The
   test may keep asserting the refusal's absence as part of its own assertion, which is not an index guard. Remove
   the diagnostic diff before you commit anything else, unless it becomes that assertion.
3. **ADDENDUM 01 step 6 stands.** SEL-090's own full `-n 6` run passed both tests (4539 passed). If no seed goes
   red, that is a finding. Name the seed and the per-test refusal output that the gate log would have needed. Make
   that the next step.

## What does not change

Spend, Parts, Exclusive, Network, the premise, Part A step 2, and every acceptance check.
