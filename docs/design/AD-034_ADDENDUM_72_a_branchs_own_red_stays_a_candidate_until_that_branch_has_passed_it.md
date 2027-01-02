# AD-034 ADDENDUM 72: a branch's own red stays a candidate until that branch has passed it

**Date:** 2026-12-31. **Status:** Accepted. Decided in the task that builds it, SEL-391
(`cc_tasks/2026-12-31_SEL-391_a_gate_still_runs_the_test_file_its_own_branch_was_last_red_on_after_a.md`), from factory's
OODA-682. The operator may override it afterwards.
**Amended:** 2026-12-31 by SEL-396 (Amendment 72.2, section 6), from REVIEW-032 F-01; 2027-01-01 by SEL-401 (Amendments 72.3 to 72.5,
section 7), from REVIEW-033 F-03.
**Amends:** AD-034-R31 (Amendment 72.1), as Amendment 62.3 left it; by section 7 also AD-034-R38, R39 and R42. No new ruling.
**Reads, does not amend:** AD-034-R56 as Amendment 62.1 left it (a last failure comes first inside the budget); R26 (nothing merges
without a gate that passed on the tip it merges); R39 (the Stop gate does not apply main's closure); R42 (a blocked branch's one re-gate). Section 7 amends the last two on another point.
**Code:** `seldon/core/gate_plan.py` (`own_reds`, `_add_earlier_reds`; for section 7, `clean_pass` and its callers); `seldon/core/gate_budget.py` (`RECENT_RED`).
**Tests:** `tests/test_a_gate_runs_the_file_its_own_branch_was_last_red_on.py`; for 72.2,
`tests/test_a_reading_that_cannot_be_trusted_settles_nothing.py`; for 72.3 to 72.5,
`tests/test_a_dirty_whole_pass_says_nothing_of_main.py`.
**Evidence:** `docs/evidence/own_red_stays_a_candidate/replay.md`.

## 1. What was wrong

R31 puts the files of the project's last recorded gate into every plan, so that what was red is run again. "The last gate" is the newest of any
change. SEL-387R's Stop gate was red three times on one file; another lane's gate passed; the fourth round passed without that file, and nobody
had repaired the branch. It does not take two lanes: in factory on 2026-12-14 a branch's own gate was cut short and named no file, and its
next Stop gate passed without the file it had been red on six times.

In five stores, ten scoped gates passed that way. Eight were the one re-gate of a branch blocked on main's red, which passed without the very file
the branch had been blocked on. No red reached main by it.

## 2. Prior art

### External

- **Fowler's page on test impact analysis**, as ADDENDUM 12 section 2 reads it: previously failing tests run whatever the map selects, after
  Microsoft's implementation. *Followed:* a red stays selected until it has passed. R31's "last gate" was a stand-in for that, and it is only right
  with one change at a time.
- **Elbaum, Rothermel and Penix 2014** (`elbaum2014cirts`, factory's held copy, as ADDENDUM 62 quotes it): what failed within a window is chosen,
  and, as that addendum reads them, a later pass does not take it out. *Departed from in one point:* this branch's own pass does take a file out of this rule. Their window is
  still applied beside it, as `failed_within_wf`, but only among files that are candidates already.
- saved receipt: 74d982383e221aa8

  By the 40 lines the search printed, no row is about choosing tests by a change's own earlier failures. One, `doc_nasa_swe_072_1`, asks for
  regression testing in general. The task's Network line is `none`, so nothing was fetched.

### Internal

- ADDENDUM 13 narrowed "last recorded gate" to a gate of a change, because a scheduled run's red is the closure's. *Followed:* neither a scheduled
  run nor a red's files run alone opens or answers a red here.
- ADDENDUM 62, section 5, accepts that a branch's own red may be left out when it does not fit, and prices the exemption. *Kept:* the files
  come first inside the budget, and never run whatever they cost.
- ADDENDUM 63 reads a pass from the rows pytest wrote, since a file not named as failed may never have run. *Followed*, for a gate that was red.
- R34: a gate on a tree with uncommitted files is no merge evidence. *Followed* by Amendment 72.2: it answers no red either.
- ADDENDA 12, 13 and 62 give no reason against this.
- saved receipt: 593079b631b5826e

## 3. The ruling, as amended

<a id="AD-034-R31-SEL-391"></a>Amendment 72.1, of AD-034-R31: A test file that a recorded gate of this branch failed on, and that no later gate of this branch has run and passed, is a candidate of every plan of the branch while it exists in the tree, whatever the gates of other branches did between. It has the place Amendment 62.1 gives a last failure: first inside the budget, and a cause in `owed` when it is left out. What shows that a file was run and passed is a passing gate that ran tests and lists it, a passing full gate, or, for a gate that was red, the rows its runner wrote. A scheduled run and a run of a red's files alone neither open nor answer one. A branch is known by its name; a checkout on no branch has none. The files that failed in the project's last recorded gate of a change are candidates as before.

**Why the name and not the task's id.** Every recorded gate names its branch, and no name has served two tasks or come back after landing. A relaunch
starts a new branch from main, so the earlier branch's red says nothing certain about it. A kept branch keeps its name through a
rebase and through its re-gate. In the record a task-id key would have added seven plans, and in six the file passed the next time it ran.

## 4. What follows from it

- **A re-gate under R42 now runs the file it waited for.** Before, only the closure put it there, and the closure had often ended by then.
- **A session red on main's fault stays red**, whatever the other lane does. It is let go after two rounds that changed nothing (SEL-392), and R42
  re-gates the branch once main is repaired. Before, whether it ended green depended on the other lane's timing.
- **The plan and the gate's record name the files** under `always.own_red`, written only when there are any.

## 5. The prediction, and what to watch

**Gates that pass without running a file their own branch is still red on.** Before: ten of 1,516 scoped gates, none of them named in `owed`.
Expected: none, except one the budget left out and `owed` names. **Where to read it:** `tools/replay.py` beside the evidence, given a later time. It
reads the stores, and lists each recorded gate that carries `always.own_red`.

**The cost:** about ten more plans in a period like this one that gain a file, some 700 test-seconds of files, 200 net.

**What would refute it:** one such gate that is not named in `owed` (the reading is wrong); or, among the first ten gates that ran a file for this rule
alone, three or more red on a fault of main's whose branch then needed a person. That would mean the rule stops work it cannot help.

## 6. A gate on a tree with uncommitted files answers nothing

<a id="AD-034-R31-SEL-396"></a>Amendment 72.2, of AD-034-R31: Where Amendment 72.1 says what shows that a file was run and passed, read: in a gate on a tree with no uncommitted files. A gate on a tree with uncommitted files answers no red, whether it passed or was red. A file it failed on is a red of the branch like any other.

**Why.** Amendment 72.1 took any passing gate. A session can repair a file without committing, pass the gate, and discard the repair; its next
gate, on a clean tree, then passes without the file, and that pass is merge evidence under R34. REVIEW-032 found it by reading and a made-up case.

**What the record shows.** It has not happened. Of 2,180 gates of changes in five stores, up to 2026-12-31, five ran on a dirty tree, and none of
them answered a red of its branch. So the amendment changes no past plan.

**The cost** is one more run of a file, when a repair was first gated uncommitted and then committed.

**Where to read it:** `count_dirty_and_unplaced.py` in
`docs/reviews/2027-01-01_REVIEW-032_review_666_changed_lines_of_seldon_code_merged_since_f0f92bf2/` lists every such gate.

## 7. Nor does it say anything of main

Three other rulings read a passing whole gate as proof, and none said that the tree must hold no uncommitted files.

- <a id="AD-034-R38-SEL-401"></a>Amendment 72.3, of AD-034-R38: The newest passing full gate that the schedule counts from is one on a tree with no uncommitted files. A whole gate on a tree with uncommitted files does not put off the run on main, and `seldon dispatch status` does not count the age from it.
- <a id="AD-034-R39-SEL-401"></a>Amendment 72.4, of AD-034-R39: The passing scheduled run that ends a closure is one on a tree with no uncommitted files.
- <a id="AD-034-R42-SEL-401"></a>Amendment 72.5, of AD-034-R42: A passing full gate shows that main is green, and a passing full gate or a passing base run answers a red of main, only on a tree with no uncommitted files. A block that has only such a gate to wait on goes on waiting.

**Why.** A gate's record names the commit its tree stands on. A session that has not committed stands on main's commit, so its whole pass over
an uncommitted repair read as main being green. That answered main's red and spent a blocked branch's only re-gate on a main that was still red.

**One condition.** Every reader that takes a pass as proof now asks `gate_plan.clean_pass`. Before, each stated the condition for itself, which is
how two reviews in a row found one without it. 72.4 changes nothing today: the scheduled run uses a detached checkout of main's head, and its plan
records no uncommitted files. It is written down because the reader now asks.

**What is left as it was.** A red gate on such a tree still opens a red. A landed branch is still read from its finish: the merge round refuses a
worktree with uncommitted files before it gates.

**What the record shows.** In 16 stores, up to 2027-01-01, three whole passes ran on such a tree, all in hazbrief-mcp. None was on a commit of
main, so none answered a red or released a branch. Each moved the schedule's anchor, by 27.8, 4.6 and 5.7 hours, until the next clean whole gate 1.8,
5.4 and 1.0 hours later. No scheduled run was put off by it: the first was before hazbrief-mcp had a schedule, and in the other two cases the older
anchor was still less than a day old.

**The cost** is one more whole run where a session's own whole gate, run before it committed, would have counted.

**Where to read it:** `count_dirty_whole_passes.py` in
`docs/reviews/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee/` lists every such gate and each reading of main it
changes.
