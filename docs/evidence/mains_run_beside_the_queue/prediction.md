# SEL-294: the prediction, written before any code changed

**Date:** 2026-12-24. **Base:** seldon main at `d3fb31a6`. No model was called. Records were read; the only tests run are
three existing files, for `nice.txt`.

## 1. What goes wrong when a merge lands while main's run is on

ADDENDUM 13 waited for an empty lane so that "a worktree session's merge" could not "race the closure it opens".
FCT-38's reading holds for the test itself: the run has its own checkout of one commit, and a merge does not change it. A
red run closes merges from the moment it is recorded, as now. What breaks is the reading of the record afterwards, and
two commits:

| What | What it does today when a change lands during the run |
|---|---|
| `gate_plan.owed_landings` | counts the change as covered if it landed after main was checked out and before the gate started |
| `gate_budget.escapes`, red run | charges the change with a failure in a commit that did not hold it |
| `gate_budget.escapes`, green run | drops the change, so a later red run never charges it |
| `gate_plan.merged_after` | does not see the change, so main's next run is not due at once |
| the ledger commit | refused, `ledger_moved` |
| the reach table's commit | made by the run on the primary, where a merge may be going on |

All six follow from two causes: the record does not say which landings the tested commit held, and the run writes to the
primary's tree. So the record will name the landings it did not hold, read from git, and only a pass will commit.

## 2. The decision

- The run, its recording and the release trial go to a supervised child, beside the queue.
- One at a time on the whole machine, at `nice` 10 (what POSIX `nice` adds by default). A child that is due waits in line
  for the machine's one slot, and reads what is due and which commit is main's head only when it has it.
- No condition asks for an empty lane any more. "Nothing eligible to launch" stays: with work waiting, the machine is the
  work's until the run is overdue.
- A landing with `owed` causes brings a run forward at most every 12 hours (`owed_every_s`), and at once when main is red.

No source says otherwise. Memon and others 2017 (p. 1) bundle consecutive commits and "run (or cut) a milestone as
frequently as possible given the available compute resources", while commits go on landing.

## 3. Measured

Whole gates since 2026-12-12, by the mean of the one-minute load at start and end (`load.txt`): the median on a busy
machine (load 40 and more) is 2.0 times the quiet one (under 12) in seldon, 2.3 in factory and 2.1 in
critical-thinking-ai. `nice.txt` runs the same 53 tests at nice 0 and 10 in turn, beside a load of 20 to 30: the pairs
are far apart (0.9 to 1.9 times), so low priority costs something under load and three pairs do not say how much.

critical-thinking-ai's trial took 3,356 s on 2026-12-24 against a limit of 3,600 s. Slower runs would time out, and a
timed-out run of main closes main. The limit now protects only against a hang, since nobody waits. Main's run gets three
times the project's own limits: 2.3 for load, and room for low priority.

## 4. Predicted

`tools/simulate.py` replays the week 2026-12-17 to 12-24: its passes, sessions and landings, one slot (`simulate.txt`).

| | Before | Predicted | Refuted when |
|---|---|---|---|
| Hours a week a queue is held by a whole run, recording or trial | 33.9 (before SEL-293) | 0 | any launch of an eligible task waits for one |
| seldon: main's whole runs a week | 6 | 9 to 11 | over 14, which is two a day |
| factory | 7 | 8 to 12 | over 14 |
| squiddy | 6 | 8 to 12 | over 14 |
| critical-thinking-ai | 0 | 7 to 11 | over 14 |
| aacps-ai-policy | 0 | 1 to 7, of about 16 s | over 14 |
| Seconds a run takes, beside sessions against alone | about 2.0 times, busy machine | 1.5 times, at most 3 | median over 3 times |
| Share of the week the slot is in use | | 0.3 to 0.7 | over 0.9 |
| How long a due run waits for the slot | | median 0.5 h, longest 4 h | median over 3 h |

- **It fits in the week.** The two bounds are "only the causes a fresh table does not remove" and "every landing". At the
  busy-machine seconds the slot is used 0.56 to 0.70 of the time. If every run also took 1.5 times as long, 0.80 to 0.90,
  and a due run would wait a median of up to 3.2 h. That would be the sign to look at the release trials: at four a day in
  two repositories they are the largest user.
- **Why 12 hours.** With no such rule and every landing owing, the slot is in use 0.91 of the week and the median wait is
  3.2 h. At 12 hours it is 0.70 and 0.5 h. The price is that a fault a gate left out is found up to 12 hours later.
- **Red main by load.** Tests that fail only on a busy machine will fail main's run too. Main's runs since 12-10 were red
  in 6 of 26 with more or less load; more than one red in three would refute "a run beside sessions is as good a reading".

## 5. What this does not show

- The week's load came partly from the whole merge gates SEL-293 ended, so the real seconds should be lower.
- hazbrief-mcp and ai-readiness-kg made too few passes to replay.
- A pass that launches a session holds its project's pass lease until the session ends, so a run that comes due meanwhile
  starts after it. The simulation has this.
