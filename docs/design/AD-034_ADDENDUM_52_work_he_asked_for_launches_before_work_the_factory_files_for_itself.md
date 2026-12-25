# AD-034 ADDENDUM 52: work he asked for launches before work the factory files for itself

**Date:** 2026-12-24. **Status:** Accepted. Decided in the task that builds it, SEL-295
(`cc_tasks/2026-12-24_SEL-295_work_he_asked_for_launches_before_work_the_factory_files_for_itself_and_an_order_written_during_a_pass_holds.md`),
on the operator's words of 2026-12-24 10:52 EST: work out how to order things correctly. The operator may override it
afterwards.
**Adds:** AD-034-R70, AD-034-R71.
**Amends:** DN-006 decision 9 (first filed, first launched), as already amended by AD-038-R40, ADDENDUM 30 and
ADDENDUM 35: a fourth class. ADDENDUM 35's Amendment 35.1: its class is on where a project does not name it.
**Reads, does not amend:** factory F-062 (which repository goes first); ADDENDUM 36 (a recurring class holds ordinary
builds, his included).
**Code:** `seldon/core/asked_first.py`; `seldon/core/dispatch.py` (`fifo`, `order_line`, `load_dispatch_config`);
`seldon/core/fix_first.py` (`DEFAULT`); `seldon/commands/dispatch.py` (`_claim`, `_new_predecessors`, `_launch_first`);
`seldon/commands/dispatch_worktree.py` (`_launch_planned`); `seldon/commands/dispatch_lane.py`.
**Tests:** `tests/test_work_he_asked_for_launches_first.py`, `tests/test_an_order_written_during_a_pass_is_kept.py`.
**Evidence:** `docs/evidence/asked_first/` (`prediction.md`, `replay.md`, `red.txt`).

## 1. Why

On 2026-12-24 he asked for a trial. It was filed at 12:59 UTC as FAC-595 and launched at 17:10, after four other tasks, and
only because a thread moved it ahead of seven more by hand. The order did what it was told: none of its classes was work
he asked for.

The same day a thread put CTAI-154 before CTAI-151 with a `precedes` edge at 15:04. The pass then running had read its
queue at 15:03. It launched CTAI-151 at 15:07, because the claim read the task's state again and not what it waits on.

## 2. Prior art

### External

- **Reinertsen 2011** (`reinertsen2011qcon`, slide 23, held, read for ADDENDUM 35): "High Cost of Delay First" beside
  first in, first out. *Followed.*
- **Slurm's QOS and Kubernetes' PriorityClass**, as `seldon/core/lane.py` cites them: a class the operator names once, not
  a priority for each job. *Followed.*
- **Kung and Robinson 1981**, as `_claim_refusal` cites it: validate what was read before writing. *Followed:* the
  claim now validates the order too.
- saved receipt: 53dfd9a292abe997

  By the lines the search printed, its rows share words with the query and none is about the order of a queue.

### Internal

- ADDENDUM 35: the form of a class named once, and its replay. *Followed.* *Departed from:* a project had to name the class
  to have it. The book went 18 days without a merge gate setting for the same reason.
- ADDENDUM 30 and AD-038-R40: what goes ahead of both. *Followed.*
- REVIEW-017 F-01 and F-03: what a claim reads again. *Followed,* and extended.
- saved receipt: 1aa81b7175467a8f

## 3. Ruling

- <a id="AD-034-R70"></a>**AD-034-R70. Work he asked for launches before work the factory files for itself.** The order is: the coordination lane, finished work waiting to land, a fix for a fault that has recurred, work he asked for, everything else; first filed first within each. A task he asked for is one whose author line (`**Authored by:**` or `**Author:**`) opens with a thread he speaks in, as `dispatch.asked_first.authors` names them; the default names a Desktop thread and a Claude app thread. A line that opens with a check-in, a review, a diagnosis, a return, a dispatched session or the tick is never one, whatever it quotes. This class and the recurring-fault class (Amendment 35.1, with factory's register) are on in every repository, and `false` under either's key turns it off. No task file sets a priority. `seldon dispatch status`, the pass's `order:` line and each launch name the class that put a task where it is.
- <a id="AD-034-R71"></a>**AD-034-R71. An order written during a pass is kept by that pass.** The claim reads the chosen task's unfinished predecessors again, by c2's own rule. If one has appeared, the pass does not claim the task, says so in one line, and evaluates the queue again in the same pass. The serial pass, the build launched beside a check-in and the parallel pass all do this; the lane's look makes the same check and looks again at its next tick.

## 4. What follows from it

- **The author decides, not the kind of task.** A diagnosis a Desktop thread wrote because he asked (DIAG-034, DIAG-035) is
  his. A diagnosis the tick wrote never is.
- **A thread's own follow-up is in the class too.** The line does not say whether he spoke of it. SEL-295 step 2 takes a Desktop
  thread as the place he speaks to the factory.
- **A task held by a new order writes no `dispatch_refused`.** It is not a failure, and factory counts those records.
- **An order across repositories is not read again at the claim** (`waits_on_external`, c17). It is read when the queue is
  evaluated, as before.
- **A repository with no factory checkout beside it** cannot read the register. A task there that claims the
  recurring-fault class is ordered as ordinary work and recorded once, as Amendment 35.2 says.
- **Rejected: a priority number on a task.** It is a value nobody measured.

## 5. What to watch

The 80th percentile of the wait from filing to first launch for his tasks in factory, over 14 days, from `replay.py`:
3.2 h before; predicted 2.0 h. Beside it, the same for other work: 12.8 h before; predicted 13.1 h. Refuted if his does not
fall, or if other work's grows by more than half.
