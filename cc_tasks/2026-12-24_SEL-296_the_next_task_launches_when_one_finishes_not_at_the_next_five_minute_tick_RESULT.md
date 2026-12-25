# RESULT: SEL-296, the next task launches when one finishes

**A process that finishes a task now asks launchd for the next pass at once, instead of leaving it to the five-minute
tick.** In a trial through the real wrapper and the real launchd, the second of two tasks launched 31 s after the first
finished, on a machine at load 152. The live effect in the four repositories is predicted below and not yet measured: it
starts with the release that holds this merge.

Recall used: seldon:AD-037-R9

**Failure class:** none (a decided interval) | seen before: first | cause: launchd starts the job every 300 s and skips a firing that falls while it runs, so after a finish the next pass started a whole interval later whether or not work was waiting (record: docs/evidence/next_pass_at_a_finish/before.txt, from the `dispatch_finished` and `dispatch_launched` events of four repositories and their wrapper logs since 2026-12-17) | change: removes the cause | sfv: none

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## Finish to launch, before and after

| Repository | Gaps | Median before | Of it, the wait for the pass | Median predicted after |
|---|---:|---:|---:|---:|
| factory | 77 | 6.4 min | 4.9 min | 1.5 to 2.0 min |
| critical-thinking-ai | 41 | 5.9 min | 5.2 min | 0.8 to 1.5 min |
| seldon | 28 | 8.1 min | 5.3 min | 3.0 to 4.0 min |
| squiddy | 28 | 6.5 min | 5.3 min | 2.0 to 3.0 min |

The command, run from seldon's checkout; for the "after", put the time of this release in `--since`:

`python3 docs/evidence/next_pass_at_a_finish/read_gaps.py --since 2026-12-17 ../factory ../critical-thinking-ai ../seldon ../squiddy`

- **It counts more gaps than the task's table** (68, 29, 24 and 24). The medians agree within 0.4 minutes. The task gives no
  command for its count, so I could not find which gaps differ. Squiddy's total, 11.1 h against 2.4, is the one large
  difference; I did not look into it.
- **What is left is the pass's own work before it launches,** 0.7 to 2.9 minutes. This task does not change it.
- **Refuted if** the median wait for the pass is above 1 minute in any repository with ten gaps or more, or if one pass
  launches a second build in place (`prediction.md`, written before the change).

## What changed

- **The asking** (`seldon/commands/dispatch_next_pass.py`, new). The process that finished a task starts a small detached
  helper. It waits until the launchd job is not running, then runs `launchctl kickstart`. The waiting is needed: launchd
  drops a request made while the job runs (`launchd.md`).
- **The next pass is an ordinary one.** It comes through launchd, the wrapper and the console script, so the credentials,
  the release, the stop files, the lease, the grant and every premise are read again. It decides itself what is eligible;
  if nothing is, it ends.
- **An idle, refused, stopped or dry pass and a failed launch ask for nothing** and wait for the tick.

## Why the command and not the wrapper

- **Either could give a fresh release.** AD-037 ADDENDUM 11 (R26) says a process moves to a new release only by ending, so
  the next pass must be a new process.
- **A loop in the wrapper would miss many finishes.** A build beside another, and a factory check-in, finish in a detached
  supervisor after the wrapper has gone. That was 44 of factory's 77 gaps. Since the evening of 2026-12-24 factory and
  critical-thinking-ai both run two builds at a time, so most of their finishes will be of this kind.

## How the other repositories get it

**With the release, and nothing to edit.** All nine that dispatch run the same `seldon` command and declare the
`launchd_label` it needs. Seven run this wrapper; squiddy and ai-readiness-kg run copies, which a change to the wrapper would
not have reached.

## What bounds a run of quick passes

1. **Each start is paid for by a task that left the queue:** its branch landed, or its session ended well and the task was
   blocked. A kept branch that is gated again and blocked again does not count.
2. **launchd keeps 10 s between two starts** of a job. I saw a request wait 7 s for it.
3. **The first pass that finishes nothing ends the run.** In the trial that was the third.

## Evidence

| Check | Result |
|---|---|
| The two-task test on main's code (`red.txt`) | fails: the second task never launches |
| The new tests | 24 passed |
| Existing tests of the passes and the supervisor | 183 of 184 passed; the last, one case of the serial transcript, failed at load above 200 and passed when run again, as it does on main's code |
| Real launchd, real wrapper, stub sessions (`trial.txt`) | 2 launches in 2 passes, then an idle one; 31.3 s |

Both throwaway launchd jobs were removed.

## Worth knowing

- **Files outside the task's Touches:** the new module and `seldon/commands/dispatch_worktree.py` (three lines, for the
  supervisor). `scripts/jobs/seldon_dispatch.sh` is in Touches and did not need to change.
- **A finish now costs one more idle pass when nothing is waiting.** Alarms that count passes, such as the stuck alarm,
  therefore reach their count a little sooner on a busy day.
- **A copy of a repository cannot start the real one's job.** The helper checks the job's working directory first.
- **A request that fails is not lost.** `logs/dispatch/next_pass.log` says why, and the tick starts the pass as before.
- **The machine was at load 150 to 290 throughout,** so each real pass in a test took minutes. The transcript case failed
  because the pass launched nothing after trying its planted controls. I take the 30 s limit on one planted call to be why,
  and did not prove it.
- **No decision record was written.** The task keeps DN-006 as it is and asked for no new ruling. The reasons are in the
  module's own text.
