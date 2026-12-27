# SEL-343: what the code says to factory's three filings

Read 2026-12-27 on main `7f6e1720`, with this task's change on top. Line numbers are this branch's.

## In short

| Filing | Ask | Answer |
|---|---|---|
| `8d5a7a97` | 1. a pass that cannot read its opt-in | Fixed by SEL-113 (2026-12-02): it runs at one lane and says so. |
| `8d5a7a97` | 2. `no_header` pass after pass | It could still happen, and seldon said it only in the log and the record's `lines`. Fixed here: it is a stuck streak. |
| `8d5a7a97` | 3. deferrals in a record | Built here: `deferred` and `deferred_at` in `.seldon/dispatch_last_pass.json`. |
| `8d5a7a97` | 4. a Fable role at medium effort | No. The registry's two Fable roles, `judge` and `demand_judge`, both run at `high`. |
| `daedf226` | the list, the brief's count | Built here. |
| `daedf226` | an alarm after some number of passes | Not for a wait whose end is ahead. One wait has no end, and that one now rings. |
| `3131b993` | a line and an entry for a lane wait on a running lane task | Built here, once per pass, in the existing form. |
| `3131b993` | not checked: an in-place claim in flight | It had the same gap. It gets the same line and entry, reason `in_place_claim`. |

## What was still missing on main

- `_record_last_pass` wrote only rows with a `first_refusal_reason`, which has no branch for c6, and wrote them before
  the plan. All three filings still held; SEL-113, SEL-137, SEL-241, SEL-307 and SEL-334 changed other reasons.
- The log's `waits (...) on` loop read the plan's deferrals. A row whose c6 failed before the plan (a full lane, a claim
  in place) was in neither the loop nor the record. `red.txt` holds the tests failing on that code.
- The serial pass had the same gaps, and never said that an eligible task was waiting for its one slot.

## `8d5a7a97` ask 1: the opt-in

A pass whose parallel opt-in does not count runs at one lane (`_held_to_one_lane`, `HELD_LANES`,
`seldon/commands/dispatch.py`), writes one `parallel_held_to_one` and prints what holds it. It is not refused, so the
check-in lane is not refused with it. Decision: AD-037-R9 as SEL-113 amended it.

What still refuses a whole pass, check-ins included: the stop file, `dispatch.enabled: false`, an API key in the
environment, a missing commit gate, an unreadable `dispatch:` block, and the launch gates. Each writes `outcome` and
`outcome_detail` into the record (SEL-137).

## `8d5a7a97` ask 2: a task file the dispatcher cannot run

**Can it still happen to a registered task?** Yes, though no longer by a plain mistake in the file. Registration and the
pass call the same function (`static_checks`; `registration_static_failures`, `seldon/commands/cc.py`). What is left is a
change after registration:
- the project had no `dispatch:` block when the file was registered, so its headers were not checked;
- `candidacy_headers` in `seldon.yaml` gained a header;
- the model lock dropped an id the file names (`model_not_in_lock`);
- the file was edited on main by hand.

**Did anything say so?** The pass log and the record's `lines` did, and factory reads `lines`
(`nothing_eligible_work_refused`). Seldon raised nothing: `_stuck_refusals` skipped every row that is not a candidate,
except a missing file (SEL-307).

**Does it happen now?** No. In the last-pass records of all eight repositories with a dispatcher, every non-candidate is a
`filing` or `no_source_file`. So the new alarm rings on nothing the day it lands.

**Fixed here.** Such a row now counts in the stuck streak under its reason without the header list (`no_header`,
`model_not_in_lock`, `parts_undeclared`), at `dispatch.stuck_after_passes` (default 3). The four reasons that are meant
never count: `filing`, `future`, `dispatch_hand`, `no_source_file`.

## `8d5a7a97` ask 4: a model role

`models/registry.yaml` holds no role at Fable, effort medium. Fable's catalog entry supports `medium`, so what it would
take is one role entry (family `fable`, effort `medium`, and a `uses` line naming factory's diagnosis). No lock refresh
is needed: the lock resolves families, not roles. It was not added here: this task asks what the registry holds, and
the file is outside its Touches. Factory's `diagnosis.model: judge` stays right until such a role exists.

## `daedf226`: should a wait ring after some number of passes?

DN-006 ADDENDUM 09 and SEL-334 decided that a wait whose end is ahead is not stuck. So the question is what ends each one:

| Reason | What it waits for | What ends it |
|---|---|---|
| `overlap`, `exclusive`, `exclusive_waits`, `one_at_a_time`, `writes_edge`, `max_parallel`, `lane_slots` | a running task, or one ahead of it in the queue | The running task's finish. One whose supervisor died is ended by the next pass (`_reap_stale`). One ahead in the queue holds only while it is itself ready: a false premise takes it out by its Issue (c13), and a waiting premise releases its slot in the same pass (SEL-137). |
| `usage_limit_trial` | the one trial launch | the trial's answer |
| `in_place_claim` | a claim made under another host name | **nothing** |

Seldon has no wall-clock limit on a session, so a hung one holds its waiters for as long as it hangs. That is a
question of how long is too long, which factory's age watch judges, and `since` now gives it the time.

**The wait with no end.** An in-place holder keeps the pass lease for its whole run. A pass that holds the lease and still
finds an in-place claim therefore has a dead holder, or one on another machine. `inplace_holder_gone` will not judge a
claim made under another host name, so no pass ever ends it, and while a claim is in flight `_stuck` counts nothing.

It can happen on this one Mac, because its host name changes. Counted from each store's `dispatch_launched` events:

| Repository | as `HexagonMBP.local` | as `MacBookPro` | changes between launches |
|---|---|---|---|
| seldon | 435 | 21 | 4 |
| factory | 1,253 | 164 | 4 |
| squiddy | 258 | 29 | 8 |
| hazbrief-mcp | 190 | 8 | 2 |
| ai-readiness-kg | 93 | 1 | 2 |
| critical-thinking-ai | 240 | 33 | 4 |
| aacps-ai-policy | 4 | 7 | 1 |

A holder that dies just before one of those changes is the case. No stranded claim was looked for in the record, so this
says it can happen, not that it has.

**Decided:** that one rings, as `dispatch_stuck` with criterion `in_place_claim`, once per claim, at the default number of
passes (`_unjudged_claim`). No other wait does. What the pass decides is unchanged: it still does not reap such a claim.
Judging the holder by something steadier than the host name would remove the cause, and is a change to what the pass
decides, so it is not made here.
