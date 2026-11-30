# AD-038 ADDENDUM 22: a held coordination-lane task is the coordinator's, not the operator's

**Date:** 2026-11-30. **Status:** Accepted. Implemented by SEL-074
(`cc_tasks/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26.md`).
**Answers:** factory `b5456536` (the held ring reached the operator for a finished coordinator check-in that waited on
no person). **Amends:** AD-038-R36 (every blocked task rings `notify`). **New:** AD-038-R52.
**Code:** `seldon/commands/dispatch.py` (`_held`, `block_reason`), `seldon/core/dispatch.py` (`held_remedy`,
`BLOCK_REASON_PREFIX`, `HELD_OWNER_*`). **Tests:** `tests/test_sel074_four_filings.py`.

## 1. Evidence

factory's filing, from its `seldon_events.jsonl` and `.seldon/dispatch_held.json`: task `000702ad`, OODA-030, a
coordinator check-in in factory's coordination lane (`^OODA-\d+`), finished its work and was refused at merge
`lane_wrote_outside` (AD-038-R41) because it wrote `scripts/lessons.yaml`. R36 rang the operator's desktop notifier for
it at 900 s and again at a day (`dispatch_held` `2e2c5171`, ring 2). Three more lane tasks rang once each. The
operator read the ring, titled with the check-in's own "changes that need judgment", as a day-old ask of his. None was
his: the lane is the coordinator's (AD-038-R40), and factory cleared all four itself (FAC-87R).

In passing the filing found a second defect, an erratum and not a ruling: `held_remedy` tested
`reason.startswith("merge_blocked")`, but the dispatcher writes its block reasons as `dispatcher: merge_blocked (exit
...)` (`block_reason`), so the merge-specific remedy never matched. It now reads past the writer's prefix, named once
as `BLOCK_REASON_PREFIX`.

## 2. Prior art

### Internal

- AD-038 ADDENDUM 15 adopted R36 from the SRE book's rule that a page goes to a person who must act; this ruling applies
  the same rule to who that is.
  - internal receipt: query "actionable page" | repo seldon@3fd1ec08afcd420c61edd3181a622249c3df5f92 | hits docs/design/AD-037_ADDENDUM_06_a_parts_own_check_line_is_read_and_a_wait_on_a_producer_rings.md:48, docs/design/AD-038_ADDENDUM_15_a_blocked_task_rings_with_its_age_a_session_cannot_end_with_what_the_merge_refuses_and_a_stale_schema_says_so.md:42
  - internal receipt: query "alert routing owner actionable page notify coordinator" | repo seldon@3fd1ec08afcd420c61edd3181a622249c3df5f92 | hits none

### External

Cited from memory (this task's Network line is `none`).

- **Beyer et al., *Site Reliability Engineering* (O'Reilly 2016), ch. 6:** every page should be actionable by the
  person it reaches. A ring the operator cannot act on, for work its owner clears, is noise that trains him to ignore
  the ring.
- **Prometheus Alertmanager's routing tree (`route`, `receiver`, matched on labels):** an alert goes to the receiver
  that owns it, decided by what the alert carries. Adopted: the ring carries `owner`, read from the task's lane
  membership, and the operator's receiver (`notify`) gets only `person`.

## 3. Rulings

- **AD-038-R52. A held task in the project's coordination lane (its graph name matches `dispatch.coordination_lane.name_pattern`) is the coordinator's: its ring is recorded as `dispatch_held` with `owner: coordinator`, which is what the coordinator reads, and `notify` is not run for it; every other held task's ring carries `owner: person` and rings `notify` as R36 says; the ring's remedy reads a dispatcher block reason past its `dispatcher: ` prefix.**
  This amends R36, which rang `notify` for every blocked task. Whether `lane_wrote_outside` waits on a person: no. It
  is the lane's own session writing outside its declaration, and the coordinator that owns the lane is the one that
  clears it, as factory did in FAC-87R. Its timing, age and repeat stay R36's.
