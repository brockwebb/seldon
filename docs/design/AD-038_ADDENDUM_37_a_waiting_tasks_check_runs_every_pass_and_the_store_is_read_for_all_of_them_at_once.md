# AD-038 ADDENDUM 37: a waiting task's check runs every pass, and the store is read for all of them at once

**Date:** 2026-12-28. **Status:** Accepted. Decided in the task that builds it, SEL-358
(`cc_tasks/2026-12-28_SEL-358_a_task_that_waits_for_a_later_date_costs_a_pass_almost_nothing_until_t.md`), from SEL-350's finding. The operator may
override it afterwards.
**Amends:** AD-038-R27, the launch-premise wait that the code calls R47 (Amendment 37.1). No new ruling.
**Code:** `seldon/core/events.py` (`fold`), `seldon/core/workspace_port.py` (`parsed_yaml`), `seldon/core/stations.py` (`all_premise_timeout_streaks`),
`seldon/core/prior_art.py` (`corpus_anchor`), `seldon/core/dispatch.py`, `seldon/commands/dispatch.py`.
**Tests:** `tests/test_a_dated_wait_costs_a_pass_little.py`. **Evidence:** `docs/evidence/dated_wait_cost/`, `docs/evidence/pass_slower_since_1223/`.

## 1. Why

- A task filed early waits for its date. Each one cost every pass about 3.4 s until then, though its check takes 0.03 s (SEL-350).
- The rest was the same work done again: the whole event store copied three times for each task, and `seldon.yaml` parsed several times for each candidate.
- Nothing else in the project launches or files while a pass runs.

## 2. Prior art

### External

This task's Network line is `none`, so nothing was fetched.

- **cron**, from its manual page on this machine (`cron(8)`): it "wakes up every minute, examining all stored crontabs, checking each command to see if it
  should be run in the current minute", and it reads a crontab again only when its modification time has changed. *Followed:* the cheap test runs every time,
  and the expensive reading is shared while its source is unchanged.
- **Airflow's deferrable time sensors**, the task's lead: a wait whose end is known is handed to one shared process, and its worker is freed. From memory; requires
  verification. The two Airflow pages held on this machine (`factory/corpus/inbox/`) only name sensors. *Departed from:* section 4.
- The held graphs have nothing on this. The hits are about other subjects.
- saved receipt: 16d457a2568e8286
- saved receipt: dbc5a15a635b2cf6

### Internal

- AD-038 ADDENDUM 17 section 4 (SEL-062): inside a pass the store is parsed once while it is unchanged. *Extended:* an answer read from it is now shared too.
- SEL-192 (AD-041 seam 3): inside a pass a path's place in git is asked once. *Followed.*
- SEL-352: a merge gate read old settings because they were kept. *Heeded:* what is kept here is found by the text itself, so changed text is never served old.
- saved receipt: 7f56932ffc6c56b3
- saved receipt: 5164bb477f98c0af

## 3. The ruling, as amended

<a id="AD-038-R27-SEL-358"></a>Amendment 37.1, of AD-038-R27: A waiting launch premise is run again on every pass, also when its wait names a later date; the date is never read in place of the check. What a pass reads to keep the wait's record (the open waits, the timeout streaks, the project's configuration) it reads once for all waiting tasks while the source is unchanged, and again after any change to it. Nothing read this way is kept from one pass to the next.

## 4. What was decided, and why

- **Rejected: passing a task over until the date it names.** SEL-350 proposed this. It would save the last 0.5 s and give up three things:
  - A check can pass before the date it names ("the date has come, or the file exists"). The rule would need a reader that tells a bare date comparison from every
    other command.
  - A second premise of the task that turns false would be found only at the date. Today it is found on the next pass.
  - The task's file would need watching for changes. Today it is simply read.
- **A fold, not a cached list.** `fold` keeps one small answer for each question and drops it when the store grows, so no reader is given another's list.
- **Configuration is kept by its text.** The file is read each time, which costs almost nothing. Only the parse is saved. A path or a modification time as the key could
  serve an old copy during a pass that lasts as long as its session.

## 5. What this does not cover

- A process outside a pass, such as `seldon dispatch status`, still reads everything each time.
- Factory's own launch premise (`cost_manager.py`). Factory has a task for it.

## 6. What it should do, and what would refute it

The median time from lease to claim in factory, at a load of 30 or less, falls by about 2.5 s for each waiting task once factory runs a release that holds this. If it
does not, SEL-350 is wrong about its largest cause.

## 7. How it is undone

Revert the SEL-358 commits. No stored record needs changing.
