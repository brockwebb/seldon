# RESULT: SEL-075, AD-037-R9's demand condition is ruled on: withdrawn; an opt-in states its measured baseline and starts at two; the disk preflight reserves running launches

**Task:** `fc28ac6b`. **Answers:** factory's filing `195f99d3`
(`cc_tasks/2026-11-30_filing_from_factory_ad037_r9s_demand_condition_cannot_be_met_where_queues_are_refilled_daily.md`).
**Ruling:** AD-037-R9 amended (pending register record `docs/decisions/register/pending/00001_6c32b5d45ada7f56_seldon-ad-037-r9_amend.yaml`),
grounded in `docs/design/AD-037_ADDENDUM_10_the_demand_condition_is_withdrawn_an_opt_in_states_its_baseline_and_the_disk_preflight_reserves_running_sessions.md`.

Recall used: seldon:AD-037-R9, seldon:2026-11-29_SEL-068_the_worktree_station_is_live_so_a_parallel_supervisor_inspects_its_session_RESULT

(R9 is the record ruled on. SEL-068's RESULT "Open" says an accepted record anchored at AD-037-R9 naming a project
takes effect for it, so the ruling keeps that mechanism and changes only what the record must state. The other hits
were read as the task cites them and did not change the approach: AD-038-R4 and AD-037-R25 govern where session
records land, which this task does not touch; SEL-065's RESULT gave `parallel_hold`, extended here; AD-037-R3,
squiddy R-236 and R-258 share words only.)

## First step

- No `*ad037_r9s_demand_condition_is_ruled_on*ADDENDUM*.md` exists; the base task stands as written.
- Both premises hold: the filing is on main; `cost_manager.py status --project seldon --unit seldon_sessions` read
  `inside: grant 13,000,000, spent 9,480,331, remaining 3,519,669` for the week ending 2026-12-05 02:00 UTC.

## Part A: the ruling

**R9's four reasons, read from seldon's record and code today** (ADDENDUM 10 §1 has each in full):

| Reason | Holds today? | From |
|---|---|---|
| 1. The weekly budget binds; parallel spends it faster | **No.** Spend is held by a mechanical weekly grant per project; parallel sessions reach it sooner, never past it. The operator ruled the allowance is to be used in full (factory F-045 as amended, DN-009-D1, D2). | the grant reading above |
| 2. A worktree cost 1.1 to 2.1 GiB and the disk filled | **In part.** c12 compares statvfs free space on the worktree volume with the branch's git-measured tree × `disk_need_factor` (2). Worktrees already on the volume count only through the space they occupy. Nothing reserved what a session already admitted may still write, so two parallel launches could share one free space. Built now (Part B). | `seldon/core/dispatch.py` `disk_state`; `dispatch_worktree.py` the in-pass recheck |
| 3. Touches unenforced; semantic conflicts outside the write set unchecked | **Yes, narrowed.** Since 2026-10-11: Touches overlap defers a launch, the merge re-gates on overlapping files, protected paths (AD-038-R49), lane writes (R41), the union check (AD-034-R7), merge evidence (R26), the scheduled full suite on main and its closure (R38, R39). Still: Touches is an audit outside a lane, and a task main did not touch is not re-gated. CooperBench names this as the failure isolation leaves. It sets the first step at two and the watch, not a hold. | AD-034 §6 and ADDENDA 03, 11 to 13; AD-038 ADDENDA 16, 18 |
| 4. Without R6, two unsupervised sessions double the blind time | **No.** `stations_live()` read `{a, b, c, d, worktree: true, all: true}` on 2026-11-30. | `seldon.core.stations` |

**The demand condition, measured.** As `qc.parallel_baseline` reads each store (7 days to 2026-12-01T00:50Z):

| Repository | Tasks first launched | Wait median (h) | p80 (h) | Over 24 h | Merged | Merge-blocked |
|---|---|---|---|---|---|---|
| seldon | 40 | 3.4 | 6.1 | 2 | 37 | 10 (21%) |
| factory | 268 | 0.1 | 3.1 | 0 | 255 | 12 (4%) |
| critical-thinking-ai | 68 | 4.7 | 8.2 | 0 | 57 | 6 (10%) |
| squiddy | 35 | 2.5 | 5.3 | 1 | 33 | 0 (0%) |
| hazbrief-mcp | 28 | 0.5 | 6.4 | 1 | 28 | 5 (15%) |

Waits are real and sit under the 24-hour bar; the bar measures how often a coordinator refills a queue.

**Disk, measured 2026-11-30 (block count of each `.claude/worktrees/*`):** 37.8 GB free of 995 GB. seldon 16 worktree
directories, 1.18 GB; factory 21, 1.46 GB; squiddy 7, 10.33 GB (median 1.20); hazbrief-mcp 3, 8.43 GB (median 2.81);
critical-thinking-ai 13, 2.14 GB. Script: `/tmp/sel075_measure.py` (read-only; its quantile was replaced in the table
above by the shipped code's nearest-rank one, so the addendum and status print the same figures).

**The ruling (register: `seldon decision amend seldon:AD-037-R9`, decided by `cc:fc28ac6b`, receipts the addendum
line 105, this task and the filing; `seldon decision check`: `register: clean`):** the demand condition is withdrawn.
A project runs above 1 only while an accepted record anchored at AD-037-R9 names it, and that record states its
baseline as `seldon dispatch status` prints it and sets `max_parallel: 2`. After 7 days at 2 the project records the
same reading; if its merge-blocked share of finishes is above the baseline's it returns to 1 and files to seldon. Under
`max_parallel` above 1 the disk preflight admits a launch only when free space less the allowances of the launches
still running covers its need. AD-037-R9 is the id kept, so `qc.parallel_opt_ins` reads opt-in records unchanged.
`statement_check` is cleared (null): the new statement has had no AD-033-R8 validator pass.

**Why two (step 4).** CAID (held, verified): "The optimal degree of parallelism depends on two factors: the intrinsic
parallel structure of the task and the delegation capacity of the central manager"; neither is measured here.
CooperBench (held, verified): "performance drops from 68.6% with 2 agents to 46.5% with 3 agents". Two is the smallest
step that measures anything, and seldon merges one branch at a time under the lease (CAID: "integration remains
sequential and test-gated").

**Prior art.** Internal arm (11 repositories, 6 queries) and library arm (factory-kg, seldon-biblio, library) receipts
are in ADDENDUM 10 §2; `seldon prior-art verify` on the addendum: **PASS** (sha256 1dda10e8d0f8, the addendum as
committed). Every CAID and CooperBench passage cited was matched against the held PDFs in
`factory/corpus/inbox/` by `/tmp/sel075_quotes.py`: 6 of 6 held. The Kubernetes requests-versus-allocatable rule is
not held in any library graph (the receipt shows the failed search) and is cited from memory as unverified.

## Part B: what the ruling needs, and the return

**Built**, each test failing first (`tests/test_sel075_parallel_ruling.py`; red: 7 failed, `AttributeError`/`KeyError`
on the missing `disk_reserved`, `disk_recheck`, `parallel_baseline` and `baseline` before the code; green: 7 passed):

1. `seldon.core.dispatch.disk_reserved(events)`: the summed c12 `need_bytes` of every launch whose task's newest
   `dispatch_launched` has no later `dispatch_finished`; launches with no c12 are named `unmeasured`.
2. `disk_state(..., reserved_bytes=)`: when given, the reading carries `reserved_bytes` and `ok` is
   `free - reserved >= need`; when None (the serial pass) the reading is byte-for-byte as before.
3. `evaluate(..., disk_reserved=)` passes it to c12; `evaluate_queue` computes it from the store only when
   `running_ids` is given (the parallel pass and its survey), so the serial views are unchanged.
4. `dispatch_worktree.disk_recheck`: the parallel pass's between-launches recheck now reserves each launch made
   earlier in the same pass (its `dispatch_launched` is in the store by then).
5. `qc.parallel_baseline(events)` and `qc.baseline_words`: the 7-day baseline; `PARALLEL_BASELINE_DAYS = 7`,
   `PARALLEL_FIRST_MAX = 2`, named constants with their basis.
6. `parallel_hold`: payload gains `baseline`; the `parallel` line of `seldon dispatch status` names ADDENDUM 10, the
   `max_parallel: 2` start and the measured baseline, held or opted in. Seldon's own line now reads: "every station is
   live; held only by the absence of an accepted record anchored at AD-037-R9 naming this project (one written now
   takes effect; AD-037 ADDENDUM 10: the record states this baseline and sets max_parallel: 2); last 7 days: 40
   launch(es), wait median 3.4 h, p80 6.1 h, 2 over 24 h; 37 merged, 10 merge-blocked (21% of finishes); ..."

**Tests run.** The new file: 7 passed. Every test file that names `disk_state`, `c12`, `parallel_hold`,
`pass_parallel`, `serial_transcript`, `evaluate_queue` or `max_parallel` (24 files, including
`tests/test_dispatch_serial_transcript.py` and `tests/test_dispatch_parallel_held.py`), with Neo4j:
**495 passed in 1262 s**, `-n 6`. The whole suite was not run here; the dispatcher's merge gate runs it.

**The return.** `seldon cc return ... --to factory --answers seldon:2026-11-30_filing_from_factory_ad037_r9s_demand_condition_cannot_be_met_where_queues_are_refilled_daily`
filed `factory/cc_tasks/2026-12-01_FAC-143_ad_037_r9_s_demand_condition_is_withdrawn_factory_may_opt_into_paralle.md`
(task `ea0070c9`), registered there, and closed filing `195f99d3` (proposed -> completed, AD-036-R17). The body is
`### For factory` below.

**Not done, by the task's "What not to do":** no opt-in record for any project; no `max_parallel` changed; the AD-037
base document's R9 text is left as written (editing it would move the source digest of every record sourced there);
the register and ADDENDUM 10 carry the amendment, as ADDENDUM 09 did for R25.

## For the consumer

Factory asked three things (`195f99d3`): whether R9's demand condition stands, which of its four reasons hold, and that
the answer be said where a consumer reads it. It is withdrawn (AD-037-R9 as amended, ADDENDUM 10); reasons 1 and 4 no
longer hold, 2 holds in part and is closed in the dispatcher, 3 holds and sets the first step at two; and the
`parallel` line of `seldon dispatch status` now prints the ruling and the project's own baseline.

### For factory

**Title:** AD-037-R9's demand condition is withdrawn: factory may opt into parallel dispatch at two, stating its measured baseline
**Spend:** est. 0.15M agent tokens. Basis: one status read, one register record and its note, one `seldon.yaml` line, and a 7-day re-reading later; no model calls of its own.
**Network:** none

Seldon answered `195f99d3` in SEL-075 (`seldon:fc28ac6b`): AD-037-R9 is amended by AD-037 ADDENDUM 10.

0. Check that SEL-075 is merged: `grep -q 'def disk_reserved' ../seldon/seldon/core/dispatch.py` and
   `grep -q 'PARALLEL_FIRST_MAX' ../seldon/seldon/core/qc.py`. If either fails, stop and write the RESULT saying so.
1. **Whether a project may opt in now: yes.** Every station R9 names is live and the demand condition is withdrawn.
   What holds factory at one is only the absence of its own record. The disk preflight now reserves the allowance of
   every running launch before admitting another, so two sessions cannot be admitted against the same free space.
   `dispatch.gate_command` stays required above 1 (AD-034); factory declares one.
2. **What it measures first: nothing by hand.** Run `seldon dispatch status` in factory and copy its `parallel` line:
   "last 7 days: N launch(es), wait median X h, p80 Y h, Z over 24 h; M merged, K merge-blocked (S% of finishes)".
   That is the baseline (`seldon.core.qc.parallel_baseline`, 7 days, read from factory's `seldon_events.jsonl`). On
   2026-12-01T00:50Z it read 268 launches, median 0.1 h, p80 3.1 h, 0 over 24 h; 255 merged, 12 merge-blocked (4%).
   Also read `df` on the volume and clear finished worktrees first (factory DN-010 item 1); the preflight reserves
   what running sessions may write, it does not remove what finished ones left.
3. **The record it writes.** In factory's own register, `seldon decision accept --from <yaml> --decided-by <factory's
   decider> --receipt <the status line's file and line> --reason "AD-037-R9 as amended (ADDENDUM 10): baseline ..."`,
   with `kind: decision`, `scope: [factory]`, `rationale: {path: <factory's note recording the baseline>, anchor:
   AD-037-R9}` (the anchor is what `qc.parallel_opt_ins` reads), and a statement that names the baseline figures and
   `max_parallel: 2`. Then set `dispatch.max_parallel: 2` in factory's `seldon.yaml`. `seldon dispatch status` should
   then print "opted in (AD-037-R9); max_parallel above 1 takes effect; compare with the record's baseline". Write no
   record for any other repository.
4. **What it watches after opting in.** For 7 days at 2: the `parallel` line's figures against the baseline (the
   merge-blocked share is the return rule: above the baseline's share, set `max_parallel: 1` again and file to seldon);
   `merge_blocked` finishes by reason (`rebase_conflict`, `regate_red`, `union_invalid`, `lane_wrote_outside`); each
   finish's `undeclared_writes` (Touches the task did not declare; CooperBench's "conflict-free yet ... incompatible
   assumptions" shows up here and in `regate_red`); c12 refusals whose reading carries `reserved_bytes`; any
   `main_red` Issue (AD-034-R39); and the grant's burn in `cost_manager.py status`. After the 7 days, record the
   reading beside the baseline in the same note, whichever way it falls.
