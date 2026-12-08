# SEL-182R ADDENDUM 01: the operator approved it for the migration, and the promotion check is corrected

**Date:** 2026-12-07 20:40 EST. **Authored by:** factory coordinator, Desktop thread FCT-19.

## 1. Why this task runs now

The operator approved it at 2026-12-07 20:35 EST. The coordinator's question was: "let the gate run only each task's own tests while this migration is under way, with the whole suite still running on main afterwards. ... Do you want it?" His answer: "Yes, I want to shorten that. Yes, absolutely."

The migration is AD-041's (the dispatcher is layered one seam at a time, `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`), which he approved in full at 20:31 EST. Each seam must pass the merge gate, and today that gate is about 45 minutes. This task is released ahead of seam 1 (SEL-184) so the seams gate in minutes.

Read the purpose that way: before merge, the gate runs the tests the change itself changed and R56's always-run set, and nothing else; a task's own acceptance checks are run by its stop gate as they are today; the scheduled whole suite on main runs everything. The value is `budget.seconds: 0`, as the task says. Elbaum 2014 is the source for the always-run classes only. A second source the coordinator has not read (Leong 2019, named in `~/kg-archive/inbox/gate_research_2026-12-07/perplexity_gate_review_2026-12-07.txt`, not held) is reported to find history-based selection weaker than earlier work suggested; so the RESULT states plainly how many of the 22 seeds the gate catches at 0 and makes no claim beyond the replay.

This is for the migration. Whether it stays afterwards is decided from R59's reading and the escape records, not here.

## 2. Step 1's check is wrong as written; use this one

The task's step 1 says to confirm `git merge-base --is-ancestor cf556c03 <new>` for the last promoted release. Measured on 2026-12-08 01:36 UTC: the last promotion line is `release: promoted ab64177f... -> 02c698361fdf...`. 02c69836 is SEL-174R's own feature commit, which is an ancestor of the merge cf556c03 and not the other way round, so the check as written fails although the release holds the code: `git show 02c69836:seldon/core/gate_plan.py` reads the `budget` key (lines 104, 221), `seldon/core/gate_budget.py` exists there, and `git diff --stat 02c69836 HEAD -- seldon/` is empty.

Replace step 1 with: find the last `release: promoted <old> -> <new>` line in the primary's `logs/seldon_dispatch.log`, and confirm that `git show <new>:seldon/core/gate_plan.py` reads the `budget` key and that `git show <new>:seldon/core/gate_budget.py` exists. If either is not so, stop condition 1 applies.

## 3. Two things to report, not to build

1. With the gate this short, a change that breaks a test outside its own is found by the scheduled run on main, which runs once every `full_every_s` (86,400 s). Say in the RESULT how long a break could go unseen, and what the record shows a shorter interval would cost in machine time. Change no interval here.
2. A session still runs the whole suite itself where `~/GitHub/CLAUDE.md` section 5 tells it to. That file is the operator's and is unchanged. This task's own instruction (do not run the whole suite) stands.
