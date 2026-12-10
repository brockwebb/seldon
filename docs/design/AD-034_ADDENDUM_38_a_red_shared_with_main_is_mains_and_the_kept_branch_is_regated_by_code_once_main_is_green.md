# AD-034 ADDENDUM 38: a red shared with main is main's, and the kept branch is re-gated by code once main is green

**Date:** 2026-12-09. **Status:** Accepted. Decided in the task that builds it, SEL-163
(`cc_tasks/2026-12-06_SEL-163_a_red_at_the_merge_gate_whose_failing_file_is_red_on_main_s_base_or_in.md`, task
`c6a5772e`, filed by factory OODA-335 from SEL-157's after-action report, section 9 proposal 1), whose step 3 says
"Record the change as an AD-034 addendum with its prior art". The operator may override it afterwards.
**Answers:** seldon filings `a3998de4` (factory DIAG-001, ask 1: class a red before it blocks; ask 2 in part) and
`3d50239c` (factory OODA-321: R42 never redrives in a project with no slices).
**Amends:** AD-034-R42 (ADDENDUM 16), which was accepted and not built (SEL-065's RESULT: "Ruling, no code").
**Reads, does not amend:** AD-034-R37 and R38 (slices; the scheduled run on main, still due only where slices are
declared), R39 (the closure, `gate_plan.main_red`), R41 (`stations.finish_landed`), ADDENDUM 30 (finished work goes
first; the queue's order is not touched here).
**Code:** `seldon/core/gate_plan.py` (`red_class`, `r42_due`, `_green_reading`); `seldon/commands/dispatch_worktree.py`
(`_merge` records the class on a `regate_red` block and merges an R42 re-merge only on its own gate;
`regate_main_red`; the Issue says the class); `seldon/commands/dispatch.py` (the pass runs `regate_main_red` beside
`regate`); `seldon/core/dispatch.py` (`dispatch.red_shared_window_s`, default 86,400 s).
**Tests:** `tests/test_a_red_shared_with_main_is_mains_and_regates_by_code.py`. **Evidence:**
`docs/evidence/red_shared_with_main/` (`observed.md`, `replay.md`, the replay's tools and output).

## 1. Why

`observed.md`: a `regate_red` block recorded neither the failed files, nor the base, nor what the branch changed, nor
`main_red`, and no code read R42. As ruled it could not have fired: its input `merge.main_red` was written only on a
merged finish, and `main_red` needs a red scheduled run, which is due only where slices are declared. In
critical-thinking-ai, factory and squiddy (no slices) every main-red block waited for a hand. CTAI-078 waited 16.9 h
on a main that was green again at 03:13Z.

## 2. Prior art

Held copies only, as `docs/reviews/2026-12-06_after_action/evidence/published_work_notes.md` quotes them (A3, A4, A6,
A7, A9). This task's Network line is `none`, so nothing was fetched.

- **A failure on main is not the change's.** matklad, "Catch Flakes On Main" (2026, A9): "if there's a guarantee that
  every commit on the main branch passes the tests, then every failure on main is a flake, by definition", and
  "continue to redundantly run the full test suite on main". A red whose file is red on main's base, or in another
  change's gate on the same main, is that case. This addendum charges it to main.
- **A queue that keeps main green does not charge a change for its base.** Ananthanarayanan and others, "Keeping
  Master Green at Scale", EuroSys 2019 (A4): the submit queue "guarantees an always green master branch"; real
  conflicts "can only be captured post-submit". The re-gate here is that post-submit capture, run once main is green.
- **Most test failures are not the change's.** Memon and others, ICSE-SEIP 2017 (A3): of 5.5 million affected tests
  "only 63K ever failed". Luo and others, FSE 2014 (A6): "73K out of 1.6M (4.56%) test failures were caused by flaky
  tests"; "The most common approach is to run a flaky test multiple times". Gruber and others 2021 (A7), in Python:
  order dependency causes 59% of flaky tests and test infrastructure "another 28%"; reruns "can only mitigate".
- **Deliberate departures.** (a) No unconditional rerun. A re-gate runs only when the record shows main green again
  after the red: main's tip has moved, so it is not a second draw of the same gate (filing `a3998de4` ask 2). It runs
  once; red again is a park (factory F-027 item 2, R42's own "never a second time"). (b) Quarantine is not adopted:
  "nothing held recommends quarantine" (the notes' section A). (c) Culprit finding by bisection (A3's milestone
  strategy) needs runs this round cannot afford: a whole suite here takes 25 to 69 minutes. The reading uses only
  runs already on record (section 4).

## 3. Ruling, as amended

AD-034-R42 is amended (record `seldon:AD-034-R42`, an amend event). The amendment states the ruling whole, as it
stands after this addendum.

<a id="AD-034-R42-SEL-163"></a>Amendment 38.1, of AD-034-R42: A red at the merge gate is classed when it blocks, from the records alone, and the class is recorded on the block (`merge.red_class`, with `merge.base` and `merge.gate.failed_files`): `branch` when a failed test file is one the branch changed; `main` when every failed file failed in a recorded run on the base the round rebased onto, in the red scheduled run R39's closure holds, or in another task's gate in the same repository at most `dispatch.red_shared_window_s` (default 86,400 s) before it, and `merge.main_red` then names the first such run; `unshared` when failed files are named, none is the branch's, and not every one is named elsewhere; `unclassed` when the gate named no failed file. A task whose newest finish is such a block classed `main` or `unshared` is re-gated by the pass once main is green: a passing full gate at any call site, or a landed finish on one, recorded after the block, of a commit that holds the block's base and is on main, with no red scheduled run holding the closure. The pass writes one `dispatch_main_red_regated` record (the block, the green reading, why), rebases the kept branch onto main, and merges it only on a gate it runs in that round. A task this rule has re-gated once is never re-gated by it again; `branch` and `unclassed` blocks wait for a person.

  Why `unshared` is re-gated too: it is CTAI-078's class. Nothing else was red on its file when it blocked, the branch
  had changed no code, and main was green again two hours later (filing `3d50239c`'s first shape). The replay
  supports it: of 17 distinct `unshared` blocks over the two windows, 14 merged on their next round (each after a
  hand's redrive), 2 were red again and 1 has no next round (`replay.md`). The cost of a wrong re-gate is one gate
  run, and then a park.

  Why no run on main's base is made inside the round (the task's stop condition): a whole-suite gate on the base costs
  the same 25 to 69 minutes as the red gate, on a one-slot queue. The base reading uses a run already on record. The
  base run is named as a proposed task in SEL-163's RESULT.

  Why 24 h: the after-action report's N4 counts a red shared with another task's red inside 24 h (SEL-157 section 7a).
  CTAI-078's main was red at 01:03Z and green again at 03:13Z; DIAG-001's reds on `test_dispatch_parallel.py` fell
  across four days, and the replay's 15 main-classed blocks were all classed by another task's red inside the day. A shorter window would miss a quiet night's queue, and a longer one
  would class an old flake as today's main. The replay counts the window's effect (`replay.md`).

## 4. What this does not do

- No priority field and no reordering (SEL-162 and ADDENDUM 30 own the order). A re-merge runs in the pass's
  housekeeping step, as `regate` (ADDENDUM 03) does.
- No hold or stop is lifted. A re-merge goes through `_merge` whole: dirt, rebase, union, lane, spec, gate record,
  evidence, closure and the fast-forward rules all apply.
- R38 is unchanged: a project with no slices still has no scheduled run. The green reading comes from the full gates
  its tasks already run.
