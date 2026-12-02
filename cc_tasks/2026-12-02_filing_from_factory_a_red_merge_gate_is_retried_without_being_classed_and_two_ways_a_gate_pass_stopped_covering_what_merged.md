# Filing from factory: a red merge gate is retried without being classed, so a second red is a second draw; and two ways a gate pass stopped covering what merged on 2026-12-02

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory DIAG-001 (`d59adbeb`), a read-only diagnosis the age watch filed (factory
DN-015-D3) for the kind `blocked:parked: red twice`. Its RESULT and evidence are in factory:
`cc_tasks/2026-12-02_DIAG-001_why_blocked_parked_red_twice_keeps_waiting_diagnosed_read_only_RESULT.md` and
`docs/evidence/diag001/` (on main once DIAG-001 merges). Every line below is read from event stores and gate logs;
what was not read is said.

This adds to, and does not repeat, two filings of today: `d53f7a66` (a change that repairs the gate command cannot
pass a merge gate that runs main's command; a gate that ran no test is the gate broken) and "the Stop gate judges the
tree before its checks run".

## What factory saw

**1. A redrive after a red gate is a second draw from the same gate.** In the 14 days to 2026-12-02T11:43Z, across
the registered repositories, 17 tasks had a first `merge_blocked: regate_red`. 14 were redriven, a median half hour
after the red; 13 have finished a second round: 8 merged and 5 were red again.

| | task | first red: failed in | second round |
|---|---|---|---|
| merged | factory FAC-73 | `tests/test_fac46_pages_and_jobs.py` | green, same 4 files changed |
| merged | hazbrief-mcp HB-247 | `tests/test_hb154_shell.py` | green, same 4 files changed |
| merged | seldon REVIEW-003 | `tests/test_dispatch_parallel.py` | green 1.7 h later |
| merged | critical-thinking-ai CTAI-058 | `tests/test_review003f1_ctai009.py` | green, same 16 files changed |
| merged | CTAI-032, seldon SEL-043 | (various) | green after the second session changed the branch |
| merged | hazbrief-mcp HB-217, HB-223 | (not recorded then) | green |
| red again | seldon SEL-051 | `tests/test_sel019_project_new.py` | `tests/test_dispatch_parallel.py`, `tests/test_sel052_held_alarm.py` |
| red again | hazbrief-mcp HB-246 | `tests/test_hb154_shell.py` | `tests/test_hb232_emitter_classes.py` |
| red again | seldon SEL-074 | `tests/test_dispatch_parallel.py` | `tests/test_dispatch_parallel.py` |
| red again | seldon SEL-076 | `tests/test_dispatch_parallel.py` | `tests/test_friction002_auto_mode.py` |
| red again | seldon SEL-094 (`7fcf79f7`) | no test ran (0.55 s) | no test ran (0.39 s) |

`tests/test_dispatch_parallel.py` was the red in four seldon tasks' gates in four days, and `tests/test_hb154_shell.py`
in two hazbrief-mcp tasks' gates on one day. Nine of the ten reds in the "red again" rows are attributed by the
repository's own later record to main, the machine or the gate, not to the blocked branch (`seldon.yaml`'s comment on
SEL-051; SEL-078 and SEL-079 for the parallel tests; SEL-091 for the auto-mode test; HB-248 for the Chrome hang; the
gate log for SEL-094). The tenth, HB-246's second, was not traced. Each of those gates but SEL-094's ran the full
suite for 32 to 69 minutes on a one-slot queue before saying so.

Nothing classes the red before the retry. AD-034-R42 (ADDENDUM 16) rules that a `regate_red` whose merge recorded
`main_red` is redriven once main is green, and SEL-065's RESULT records it as "Ruling, no code". The merges above
record only `{"reason": "regate_red", "evidence_gate": true}`.

**2. A check the Stop gate ran committed after the session's passing gate, so the pass did not cover the tip
(SEL-094, second round).** `d53f7a66` and SEL-094's ADDENDUM 01 asked the replay to run the full gate as its last
step. It did: gate_run at 2026-12-02T10:36:52Z, commit `1adfc3b4`, tree `25b4084a`, pass, 1,290 s
(`seldon_events.jsonl` line 17511). Between `part_complete` (11:36:50Z) and the Stop gate's pass (11:39:16Z) three
commits were made on the branch, `9c2f4fe6`, `7671c4b2` and `670d7ea1`, each `record: prior-art verify <a base design
note> (pass) (AD-036-R11)` and each changing only `state/prior_art_queries.jsonl`. The merge gate then ran on
`670d7ea1`, tree `16240338` (line 17514), found no pass for that tree, ran main's command and failed in 0.39 s with
the `seldon_gate_recorder` import error. The task's three checks are `python -m seldon prior-art verify --no-record
<an addendum or erratum>`. Which code wrote a record for the base note under `--no-record` was not read; the times and
the commit subjects are the evidence. So for a task whose checks verify prior art, "the gate is the last step" cannot
be done by the session, and SEL-094 is parked on its second red with the repair of main's gate command on its branch.

**3. The change that broke main's gate command merged without the full gate its own Stop gate named.** Task
`e460f42c` (the other task numbered SEL-094; commit `9c8c7d79`) changed `seldon/commands/dispatch.py`. Its Stop gate
recorded `"gate": {"deferred": "merge_round", "reason": "unmatched: seldon/commands/dispatch.py", "tier": "full"}`
(line 17399). Its merge recorded `"regated": false, "gate": null, "gate_evidence": {"source": "stop_gate",
"checks_run": 2, "checks_evidential": 2}` (line 17404). The two checks are `pytest tests/ -k "junit or per_test or
load1 or run_boundary"` and `-k "lock_wait or lease_hold"`: two selections, not the suite, and not run through the
gate's runner. No `gate_run` with `call_site: merge_gate` exists for the task. Since that merge (06:50:28Z) every
seldon gate that starts pytest through the runner has failed in under a second (lines 17447, 17449, 17454, 17514).
Why the merge took the two selections as covering a full-tier change was not read in code.

## What factory asks

1. **Class a red before it blocks.** When the merge gate is red, run the failed test files alone on main's base and
   alone on the branch (minutes, where the suite is 32 to 69) and record on the merge which it is: red on main's base
   (`main_red`), red on neither alone (order- or load-dependent), or red only on the branch. That gives AD-034-R42 an
   input measured at the base the task rebased onto, where today it would read a scheduled run up to a day old. Say in
   the block reason and the Issue which it is, so a reader does not have to open a gate log.
2. **Say what a redrive of a `regate_red` needs.** A redrive when main's tip, the branch's tip and the gate command
   are all what they were at the red is a second draw. Either refuse it with that sentence or make it R42's one
   counted retry for the order-dependent class only.
3. **A full-tier change is covered only by the full tier.** Evidence from Stop-gate checks should not stand in for a
   gate the tier rule sent to the merge round (item 3 above), or the merge should say in its record why it did.
4. **A pass survives commits that the gate's own checks make to record files**, or the Stop gate runs the covering
   gate after its checks and before the merge reads the tip (item 2 above). Either way a session cannot be asked to
   make the gate its last step while the Stop gate commits after it.
5. **SEL-094 (`7fcf79f7`) now.** Its branch `worktree-jiggly-pondering-nautilus` holds the two-line repair of the gate
   commands (`c0e7eb46`). Until it lands, every seldon merge that needs a gate goes red in under a second and each is
   one more blocked task. Issue `af026d7e` gives the steps for landing it from the primary; a dispatched session
   cannot reach the primary, so this is a Desktop thread's governed commit or whatever path item 1 of `d53f7a66`
   decides.
