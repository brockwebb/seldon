# RESULT: SEL-083, a coordinator's held task escalates, the lane look reserves running launches' disk, and the smaller REVIEW-006 dispatcher findings

**Task:** `cc_tasks/2026-12-01_sel_083_a_coordinators_held_task_has_a_reader_or_a_page_the_lane_look_reserves_running_launches_disk.md` (`1a74cdad`).
**Branch:** `worktree-hashed-sniffing-wall`, base `25b8ce6`. Not merged or completed here: the dispatcher merges on green
and completes.
**Addenda:** none exist (`*sel_083*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-006 F-03 (Issue `7636910d`), F-04 (`bb403bf0`), F-05 (`75db4b79`), F-06 (`b34a7348`), F-07
(`409ac8c8`), F-09 (`6fca72a2`). Each is now `disposition: fixed`, `REMEDIATED_BY 1a74cdad`, with its tests as
`VERIFIED_BY`; F-03 also `CHANGES seldon:AD-038-R52`.

**Commits:**
- `b820c70`: the fix, its tests, AD-038 ADDENDUM 23, AD-037 erratum 02, the pending R52 amend record, the F-09
  measurement script.
- `6325c65`: the Issue-trace events (`seldon_events.jsonl`).
- Last commit: this RESULT.

Recall used: none. The hits were AD-038-R36, AD-037-R9 and the SEL-052/074/075/079 RESULTs and QC-001, all reached
through what the task already names (I read AD-038 ADDENDUM 22 and AD-037 ADDENDUM 10, which carry R52 and R9 as
amended, and SEL-075's tests); the squiddy REVIEW-006 RESULT is the other repository's review. None changed my approach.

## Part A

Tests in `tests/test_sel083_held_reservation_remedy.py` (19). Red proof: the file run against a `git archive` copy of
the base `25b8ce6`: 17 failed, 2 passed. The two that pass on the base are a regression guard (a person's hold rings
every time, an escalation ring of 0 never pages) and the F-09 script check.

| Finding | Fix | Tests (`test_sel083_...`) |
|---|---|---|
| F-03 | `_held` (`seldon/commands/dispatch.py`): a coordination-lane task's ring numbered `dispatch.held_coordinator_escalate_ring` runs `notify` once, saying the coordinator has not cleared it; the ring's payload carries `escalated` and `escalate_ring`; `SELDON_NOTIFY_OUTCOME` stays `held`, the log label is `held_escalated`. Only a block the dispatcher wrote (`BLOCK_REASON_PREFIX`) escalates. Default 2 (`HELD_COORDINATOR_ESCALATE_RING_DEFAULT`, its grounds beside it and in `seldon.yaml`); 0 never; 1 refused (it is the page ADDENDUM 22 removed); a ring above 1 with `held_repeat_s: 0` refused (it would never come). | `a_lane_task_held_past_the_escalation_ring_runs_the_notifier_once`, `the_default_escalation_ring_applies_when_the_key_is_absent`, `zero_never_escalates_and_a_persons_hold_still_rings_every_time`, `an_escalation_ring_that_pages_on_the_first_ring_or_never_comes_is_refused` (4), `the_escalation_key_is_optional_with_its_default` |
| F-04 | `evaluate_queue` applies the reservation whenever a launch is running (or one is stale), not only when the caller passed `running_ids`; the lane's look beside an exclusive build now reserves the build's allowance. With nothing running the serial c12 has no `reserved_bytes`. | `the_lane_look_refuses_c12_against_a_running_launchs_allowance`, `with_nothing_running_the_serial_reading_is_unchanged` |
| F-05 | `D.disk_reserved(events, live)`: a launch the store calls running but the pass does not see live (`S.live_launches`: dispatcher claims in flight, live worktree leases, `running_ids`) reserves nothing and is listed `stale`; c12 shows it as `reserved_stale`. `disk_recheck` reads the same live set (`S.disk_reservation`). | `a_launch_no_claim_or_live_lease_holds_reserves_nothing_and_is_named_stale`, `the_recheck_between_launches_reads_the_same_live_set` |
| F-06 | `qc.parallel_readings` / `parse_baseline_words` / `parallel_cap`: an opt-in record's statement must carry the baseline line `seldon dispatch status` prints, or it opts nothing in and is a finding; `max_parallel` above `PARALLEL_FIRST_MAX` needs a second baseline-stating record dated 7 or more days after the first. `parallel_findings` (the portfolio test) and the dispatcher's `parallel_opted_in` both apply it; `parallel_hold` says `held_by: first_max`. | `the_baseline_line_status_prints_is_read_back_from_a_record`, `max_parallel_above_the_first_opt_in_needs_a_comparison_record`, `an_opt_in_record_without_its_baseline_opts_nothing_in_and_is_a_finding`, `the_dispatcher_holds_a_project_above_two_without_a_comparison` |
| F-07 | `dispatch_worktree.unfiled_block_reason` writes `dispatcher: return_unfiled (merged): <detail>` from `D.BLOCK_REASON_PREFIX`; `D.held_remedy` has a `return_unfiled` branch (and reads the pre-SEL-083 `dispatcher: merged, ...` form) naming `seldon cc return <id>`, then `seldon cc complete <task file>`. The outcome is the reason's first word after the prefix, as every other dispatcher block reason already is, so no second graph property was needed (that would have touched `seldon/core/artifacts.py`, outside Touches). | `a_return_unfiled_block_rings_with_cc_return_then_cc_complete`, `the_unfiled_block_is_written_with_the_prefix_constant` |
| F-09 | Measured, not changed. See below. | `the_measurement_script_for_f09_is_runnable` |

Changed beside them: `tests/test_sel075_parallel_ruling.py` (its serial evaluation now reads the store against an
empty live set, so `r` is stale and reserves 0; `disk_recheck` takes the driver) and
`tests/test_dispatch_parallel_held.py` (`parallel_findings` takes readings; the scratch records carry a baseline
line). Both changed because the rule did, as the erratum records.

### F-03: what changed since REVIEW-006

REVIEW-006 found no reader of `dispatch_held`. Factory has one now: `scripts/coordinator_tick.py` `held_ooda_fact`
(factory `2df10b0`, FAC-132) reads a blocked OODA from the graph's blocked state and makes it the coordinator's
judgment if the dispatcher wrote the block, settled if it is a declared hold. The task offered "escalate, or name and
test the reader"; the reader is another repository's and this task may not touch it, and it does not cover a
coordinator whose tick is not running. So the escalation was built, aligned with that reader: it pages only for a
dispatcher-written block, which is the class factory's tick treats as needing judgment.

### F-09: the measurement

`scripts/sel083_measure_read_events.py` over seldon's live store (2026-12-01, 22,110,707 bytes, 16,644 events): one
`read_events` 0.32 s median, 0.40 s max over 10 reads; `disk_reserved` over it 0.009 s. `seldon dispatch status`
(wrapped `read_events`, `/tmp/sel083_count_reads.py`) read the store 8 times, 2.65 s of a 19.4 s view. The reservation
adds one read per evaluation and one per recheck, about 0.3 s per pass against a 300 s poll (0.1 percent): not material.
The events are not threaded through the pass; reading once per pass would also be wrong for the recheck, which must see
the launch the pass wrote a moment before. Recorded in AD-037 erratum 02.

## Rulings

- **AD-038-R52 amended** (`docs/decisions/register/pending/00001_5c5c4f23d106fc8a_seldon-ad-038-r52_amend.yaml`,
  `seldon decision check`: clean), from AD-038 ADDENDUM 23
  (`docs/design/AD-038_ADDENDUM_23_a_coordinators_held_task_escalates_to_the_operator_once_at_its_second_ring.md`).
  Prior art: escalation policies (PagerDuty, Opsgenie), Alertmanager `repeat_interval`, SRE book ch. 6, cited from
  memory (Network: none); the library arm was searched and holds nothing on alert routing (receipt in the addendum);
  `seldon prior-art verify` on the addendum: PASS. The page ADDENDUM 22 removed is not restored: a lane task's first
  ring still never pages, and ring 1 is refused as a setting.
- **AD-037-R9 unchanged.** AD-037 erratum 02 records that ADDENDUM 10 §4's "c12 has no `reserved_bytes` at
  `max_parallel: 1`" now holds only with nothing running, and the F-05, F-06 and F-09 changes.

## Checks

- Acceptance: `python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel083"`:
  19 passed, 4,261 deselected.
- Neighbours (`test_sel075_parallel_ruling`, `test_dispatch_parallel_held` with SEL-068's supervisor test,
  `test_sel052_held_alarm`, `test_sel074_four_filings`, `test_dispatch_serial_transcript`, `test_dispatch_disk`):
  76 passed. The recorded serial transcript holds.
- Full suite at `b820c70`, `-n 6`, detached (`start_new_session` launcher), 2026-12-01: 4,271 passed, 8 skipped,
  1 failed, 25 min 53 s, `EXIT 1` (log `/tmp/sel083_suite.log`). The failure is
  `tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships`, which is REVIEW-006 F-08 (the test
  reads `cli.commands` under SEL-079's LazyGroup and passes only when an earlier test in its worker loaded the
  commands), queued to SEL-082. It fails alone on the base `25b8ce6` too (`-p no:randomly -p no:xdist`, run on the
  `git archive` copy: 1 failed). This task does not touch it.

## Not done, stated

- The return rule of R9 as amended (back to 1 if the comparison's merge-blocked share is above the baseline's) is not
  enforced: R9 makes it the project's to apply by its own record, and the task asked only for the cap and the baseline.
- No opt-in record exists in any repository yet; the portfolio test finds no `max_parallel` above 1.

## Spend

One session; est. 600k tokens in the task file. The dispatch log's stream-json is the measured figure.
