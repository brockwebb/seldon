# AD-034 ADDENDUM 62: a file that failed lately runs inside the budget

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-337
(`cc_tasks/2026-12-27_SEL-337_filing_3a88eccc_is_answered_a_gate_does_not_pay_whatever_the_cost_for.md`), from
critical-thinking-ai's filing `3a88eccc`. The operator may override it afterwards.
**Amends:** AD-034-R56 (Amendment 62.1), as 51.5, 55.3 and 60.1 left it; AD-034-R57 (62.2), as 51.6 left it; AD-034-R31 (62.3), as
51.8 left it. No new ruling.
**Reads, does not amend:** AD-034-R39 (what main is red on runs whatever it costs); AD-034-R58 (what escapes is recorded);
AD-034-R38 (main's whole run, due where a gate names something in `owed`).
**Code:** `seldon/core/gate_budget.py` (`WHATEVER_IT_COSTS`, `RECENT_RED`, `FIRST_IN_BUDGET`).
**Tests:** `tests/test_a_gate_does_not_pay_for_a_red_that_has_passed.py`.
**Evidence:** `docs/evidence/gate_passed_reds/` (`replay.md`, `rows.jsonl`, `red.txt`, `replay.py`).

## 1. What was wrong

A gate has a budget, and one red anywhere in a project made every later gate of the window ignore it. In critical-thinking-ai a
red of 16 files, another task's, made the next merge plan 3,618 test-seconds against 250. In seldon three files that failed on a loaded
machine on 2026-12-26 kept the day's gates between 2,300 and 4,100 against 1,000, though main had passed all three by 09:50Z.

Over 14 days and 434 gates in five repositories, 397 reruns were made for an earlier red. In 330 the file had passed since on main or on a
landed branch.

## 2. Prior art

### External

- **Elbaum, Rothermel and Penix 2014** (`elbaum2014cirts`, factory's held copy, p. 5): a suite is chosen when
  "TimeSinceLastFailure(Ti) ≤ Wf". A later pass does not take it out: recent failures "are in some ways 'proxies' for code change". They
  set no limit on time before a submit, so they never say what a recent failure may cost. *Followed:* the failure still puts a file
  ahead of every other file in the budget, passed since or not. *Departed from:* it may be left out when it does not fit, on the replay's
  evidence. They add that such techniques "must distinguish between true failures and flaky failures, or risk ... magnifying the effect
  of flaky test suites by promoting their execution" (section 6). That is what seldon's record shows.
- **Memon and others 2017** (`memon2017googletesting`, p. 2, as ADDENDUM 34 section 2.1 reads it) rejected rerunning what failed recently,
  since "we would end up mostly re-running flaky tests". *Followed in part:* the signal is kept as an order, not as an exemption.
- saved receipt: e20d0af9c78bbb60

  By the 40 lines the search printed, no row is about choosing tests by their recent failures. The task's Network line is `none`, so
  nothing was fetched.

### Internal

- ADDENDUM 34 section 4.3 took a flake as a failure, and named the cost: the flaky file runs on every later plan that chooses it. *Followed;*
  this puts a ceiling on that cost.
- ADDENDUM 51 (51.5) put `must_run` and the new files inside the budget and left recent failures out of it. *Carried one step on.*
- SEL-321: the three files' reds were fixed waits that a loaded machine outlasts. *Read,* for whose fault each red was.
- saved receipt: 5d970172c2eebdfd

## 3. The choice

The task fixed it before the replay was read: of three rules, the one that saves the most test-seconds among those that would have let
through no red the change itself caused.

| Rule | Saved, of 228,751 test-seconds | Gates over budget | Caused reds let through |
|---|---:|---:|---:|
| (a) a recent failure runs whatever it costs | 0 | 62 | 0 |
| (b) inside the budget once it has passed on main or a landed branch | 35,197 | 30 | 0 |
| **(c) inside the budget, passed or not** | **38,810** | **25** | **0** |

Beside (a), (c) leaves out two red files and (b) one, in two gates. A loaded machine caused all three (`replay.md`).

## 4. The rulings, as amended

<a id="AD-034-R56-SEL-337"></a>Amendment 62.1, of AD-034-R56: Two kinds of test file run whatever they cost: those the change added, changed, or left importing or reading a test file it deleted, and those main's red run failed, where the gate answers to that run (R39). A file that failed in the last gate, or in any recorded gate or scheduled run within `failure_window_s`, comes first inside the budget, before `must_run`, whether or not a later run passed it and whoever's red it was. It is taken only while the total stays within `seconds`, in the shuffled order of its class. One that is left out is a cause in `owed`, as for classes 3 to 5 of Amendment 51.5.

<a id="AD-034-R57-SEL-337"></a>Amendment 62.2, of AD-034-R57: A candidate that failed within `failure_window_s` comes first inside the budget and no longer always runs.

<a id="AD-034-R31-SEL-337"></a>Amendment 62.3, of AD-034-R31: A scoped gate always runs the test files the branch added or changed, whatever the slices and the table say. The test files that failed in the project's last recorded gate are candidates of every plan, first inside the budget (Amendment 62.1).

## 5. What follows from it

- **A gate goes over its budget only for the change's own test files and for main's red.** A slow test file a change edits still costs what
  it costs.
- **A branch's own red may not be run again** when it does not fit. Twice in the 14 days the next gate of the branch would have passed
  without it; neither red was the change's. The gate then owes main a whole run. Exempting those files would cost 751 test-seconds more over the
  same record. It was priced after the results were read, so it was no candidate; a caused red that gets through this way is the reason to
  take it.
- **Merge gates save nothing in this record.** Stop gates save nearly all of it, which is session time.

## 6. What to watch

**`gate_budget_escape` events whose file had failed within `failure_window_s` before the gate that left it out.** Before: 0 of 69 records in
the five repositories (all 69 are seldon's). Expected: 0. One that is `attributed` to its change refutes this rule.

Beside it, gates planned over budget for a recent failure alone: 37 of 434 here. Expected: 0, since no such file can take a gate
over. A red found by a Stop gate or a release trial writes no escape, so 0 there is weaker than it looks.
