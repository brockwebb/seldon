# AD-036 ADDENDUM 23: verdict work is per note family, a stalled filing counts, and registration's verify is bounded

**Date:** 2026-12-02. **Status:** Accepted. Records as ruling text what SEL-100 built
(`cc_tasks/2026-12-02_SEL-100_verdict_work_is_filed_once_per_note_family_counts_a_stalled_filing_and_records_the_filing_in_one_write.md`,
from REVIEW-008 F-01, F-03 to F-07). Written by SEL-104. No code changes with it.
**Amends:** AD-036-R38 (ADDENDUM 21), four amendments numbered 23.1 to 23.4 below; AD-036-R37 (ADDENDUM 20, as amended
by ADDENDUM 22), one amendment numbered 23.5. **New:** none.
**Code:** `seldon/core/verdict_work.py` (`held_notes`, `family_files`, `family_sha256`, `plan`, `STALL_STATES`,
`STALLED_AFTER_S_DEFAULT`, `REGISTRATION_VERIFY_TIMEOUT_S_DEFAULT`, `PROP_FOR`, `PROP_SHA`, `GOVERNING_REF`, `render`,
`act`, `load_settings`), `seldon/commands/dispatch.py` (`_verdict_work`, which reads `filings_in_graph`),
`seldon/core/governing_commit.py` (`_bounded`, `verify_missing`), `seldon/core/prior_art.py` (`governing_notes`),
`seldon/commands/cc.py` (`register_task_file`'s `properties=`, `_REGISTRATION_OWNED_PROPERTIES`, the comment at the
registration verify), `seldon/core/dispatch.py` (`load_dispatch_config` validates `dispatch.verdict_work`),
`seldon/domain/research.yaml` (`verdict_work_for`, `verdict_work_sha256`).
**Tests:** `tests/test_sel100_verdict_work_per_family.py`; the SEL-088 and SEL-095 assertions SEL-100 updated.
**Evidence:** SEL-100's RESULT; `docs/evidence/sel089/verify_checkpoint.jsonl`; `docs/evidence/sel104/verify.txt`.

## 1. Evidence

- AD-036-R38's text says the dispatcher "files one verdict task for each note c14 holds" and "files none while a
  verdict task it filed for that note has not ended". Since SEL-100 the code reads "note" as the note's family and
  "has not ended" as excluding a stall. SEL-100's RESULT says so under "Not done, and for later": "Both readings are
  now code, not ruling text." A ruling the code has overtaken is a decision silently overridden. This addendum makes
  the change explicit.
- REVIEW-008 found the gaps these readings close (`docs/reviews/2026-12-02_REVIEW-008_*/review.md`):
  - F-01: two held members of one family got two filings for one piece of work, because c14 judges a member by its
    family's verdict (AD-036-R40) and the work was keyed per member.
  - F-03: the filed task's bare `AD-036` resolved in a consumer that has its own `AD-036_*.md`, so a consumer's own
    note could hold the task that clears c14.
  - F-04: a filing left `proposed` never ended, so the bound never spent and `prior_art_work_exhausted` never rang.
  - F-05: the filing and its record (`prior_art_work_filed`) were two writes; a failed event append after a filing
    would cause a second filing.
  - F-07: registration's verify (R37) was unbounded, and registration runs inside MCP calls and dispatcher passes.
- SEL-100 made each of those a test that was red first on `26cfab04` and green on `f0fb72b6`, and its full suite
  passed (4716 passed, 8 skipped).
- The registration bound's basis, recounted for this addendum from `docs/evidence/sel089/verify_checkpoint.jsonl`
  (139 recorded verifies across nine repositories, `seconds` per row): median 55.3 s; p95 211.1 s (Python
  `statistics.quantiles`, exclusive method; 209.3 s by the inclusive method); max 326.4 s; none over 600 s. The one
  verify known to take longer, over 10 minutes, rebuilt old library releases (SEL-039; `scripts/sel089/verify_all.yaml`).
- The stall interval has no measured basis. No verdict task has yet been seen staying `proposed`. The nearest record is
  SEL-084's census (`docs/evidence/sel084/unverified_notes.md`): the hand recoveries R38 replaces ended holds 3 to 6
  hours after they began. A launchable task launches within one poll interval (`dispatch.poll_interval_s`, 300 s).

## 2. Prior art

### Internal

- The idempotency gate at the write. arnold's failure-mode taxonomy names "an anti-duplicate / idempotency gate at
  every write (upsert on a natural key, so the same workout, metric row, or Issue can't be filed twice)" as the
  remedy for its class B. One of its cases was a double-filed Issue (B8). Amendment 23.3 is that gate for a verdict
  filing. The natural key is the family head and `family_sha256`, written on the registration's own
  `artifact_created`, so there is no second write that could fail on its own.
  - internal receipt: query "idempotency key" | repo seldon@374171b757fcb53b08f0d2cdde46cd588e965a94 | hits none
  - internal receipt: query "idempotency key" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:60, docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:48, docs/design/2026-11-27_DN-059_ADDENDUM_01_a_release_finds_its_predecessor_by_its_seal_and_a_stopped_release_keeps_its_label.md:26, docs/design/2026-11-28_DN-042_ADDENDUM_04_a_unit_approval_caps_the_document_a_spent_grant_holds_the_breakers_restart_cost.md:30, docs/design/2026-11-27_DN-042_ADDENDUM_03_held_calls_reach_the_cost_ledger_an_approval_names_the_document_the_grant_is_a_cap.md:31
  - internal receipt: query "idempotency key" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "idempotency key" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits docs/2026-06-08_failure-mode-taxonomy.md:260, docs/2026-06-08_failure-mode-taxonomy.md:270, docs/2026-06-08_failure-mode-taxonomy.md:44, docs/2026-06-08_failure-mode-taxonomy.md:81
  - internal receipt: query "idempotency key" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "idempotency key" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits docs/tevv/answers/A1.md:18, docs/tevv/context/A1.txt:1
  - internal receipt: query "idempotency key" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
  - internal receipt: query "idempotency key" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits none
  - internal receipt: query "idempotency key" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "idempotency key" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "idempotency key" | repo factory@763f43851cd2eeb43a1d2af8b661cb362bc823f9 | hits none
- The internal arm holds no note that names the transactional outbox:
  - internal receipt: query "transactional outbox" | repo seldon@374171b757fcb53b08f0d2cdde46cd588e965a94 | hits none
  - internal receipt: query "transactional outbox" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits none
  - internal receipt: query "transactional outbox" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "transactional outbox" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
  - internal receipt: query "transactional outbox" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "transactional outbox" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
  - internal receipt: query "transactional outbox" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
  - internal receipt: query "transactional outbox" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits none
  - internal receipt: query "transactional outbox" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "transactional outbox" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "transactional outbox" | repo factory@763f43851cd2eeb43a1d2af8b661cb362bc823f9 | hits none
- A bounded retry is the line's existing rule. AD-036 ADDENDUM 21 (R38's bound, `max_filings_per_note`) and squiddy's
  one-call runner ("failures as rows under a bounded retry") both use it. Amendment 23.2 changes only what counts as a
  spent try: a filing nobody started.
  - internal receipt: query "bounded retry" | repo seldon@374171b757fcb53b08f0d2cdde46cd588e965a94 | hits docs/design/AD-036_ADDENDUM_21_a_held_fail_gets_its_verdict_work_filed_by_the_dispatcher_and_the_newest_verdict_still_governs.md:150, docs/design/AD-034_ADDENDUM_10_a_session_its_transport_cut_off_is_resumed_and_the_merge_projects_what_it_numbers.md:39, docs/design/AD-036_ADDENDUM_21_a_held_fail_gets_its_verdict_work_filed_by_the_dispatcher_and_the_newest_verdict_still_governs.md:129, docs/design/AD-038_ADDENDUM_07_the_ooda_as_a_knowledge_source.md:37, docs/decisions/REGISTER.md:9
  - internal receipt: query "bounded retry" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits docs/design/2026-09-20_checkpointing_one_call_runner.md:45, docs/decisions/register/00039_squiddy-r-46_accept.yaml:15, docs/decisions/register/00039_squiddy-r-46_accept.yaml:33, docs/design/2026-09-25_daemon_livelock_at_size_deferral.md:46, docs/design/2026-12-02_DN-056_ADDENDUM_03_a_kit_step_recalls_an_evicted_held_file_it_must_read_and_a_failed_recall_is_the_machines_fault.md:29, docs/design/2026-12-01_DN-066_a_kit_pass_imports_seldon_from_a_clone_at_the_commit_it_started_with.md:83, docs/S-008_rules.md:1792, docs/decisions/register/00767_squiddy-r-46_amend.yaml:1, docs/decisions/register/00726_squiddy-ex-req-15_amend.yaml:1, docs/decisions/register/00196_squiddy-ex-req-15_accept.yaml:1, docs/decisions/register/01022_squiddy-r-218_accept.yaml:1, docs/EXTRACTION_DESIGN_SPEC.md:38, docs/EXTRACTION_DESIGN_SPEC.md:546, docs/decisions/REGISTER.md:9
  - internal receipt: query "bounded retry" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "bounded retry" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits docs/KG-002_delivery_report.md:188
  - internal receipt: query "bounded retry" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "bounded retry" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits docs/architecture/2026-07-18-concept-anchored-extraction.md:73, docs/specs/2026-07-01-ooda-self-healing-design.md:73, docs/specs/2026-07-18-concept-map-pass-design.md:274, docs/architecture/2026-07-18-concept-anchored-extraction.md:134, docs/architecture/2026-07-18-concept-anchored-extraction.md:151, docs/specs/2026-07-01-ooda-self-healing-design.md:101
  - internal receipt: query "bounded retry" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits cross_project/synthesis/G4_operations.md:115#sha256=450610d40d9a, 2026-10-02_squiddy_seldon_audit.md:137#sha256=fa6347788ab9
  - internal receipt: query "bounded retry" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits docs/decisions/register/00318_hazbrief-mcp-hbd-296_accept.yaml:1, docs/decisions/REGISTER.md:10
  - internal receipt: query "bounded retry" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "bounded retry" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "bounded retry" | repo factory@763f43851cd2eeb43a1d2af8b661cb362bc823f9 | hits docs/design/2026-11-30_DN-010_what_fct10_settled_a_missing_piece_is_work_he_is_one_node_stops_by_stakes_and_the_disk.md:20, docs/decisions/register/00083_factory-f-054_accept.yaml:42, docs/decisions/register/00083_factory-f-054_accept.yaml:1, CLAUDE.md:108, docs/se/strs.md:84, docs/decisions/REGISTER.md:9
- No note in the line rules on a filed task that stalled:
  - internal receipt: query "stalled task counts as ended" | repo seldon@374171b757fcb53b08f0d2cdde46cd588e965a94 | hits none
  - internal receipt: query "stalled task counts as ended" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits none
  - internal receipt: query "stalled task counts as ended" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "stalled task counts as ended" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
  - internal receipt: query "stalled task counts as ended" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "stalled task counts as ended" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
  - internal receipt: query "stalled task counts as ended" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
  - internal receipt: query "stalled task counts as ended" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits none
  - internal receipt: query "stalled task counts as ended" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "stalled task counts as ended" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "stalled task counts as ended" | repo factory@763f43851cd2eeb43a1d2af8b661cb362bc823f9 | hits none
- Time limits are computed from recorded durations. factory's DN-013 ("time limits are computed from recorded
  durations with a point to look and a point to stop") sets the point to stop at "`S = 2 × the longest recorded
  passing duration in the category` (Berndt eq. 4)" once the category has 20 or more passing runs. seldon adopted that
  rule for check limits as AD-034-R50 (AD-034 ADDENDUM 23).
  - Read on SEL-089's 139 verifies, the rule gives 2 × 326.4 s = 652.8 s. Amendment 23.5's configured 600 s default
    is 53 s below that. Section 4 states the departure.
  - DN-013 also says that "a staleness bound is a freshness rule, not a wait" and leaves staleness bounds "not
    decided here". The stall interval of amendment 23.2 is a staleness bound of exactly that kind, so no internal rule
    computes it.
  - internal receipt: query "longest recorded passing duration" | repo seldon@5844fd368aa953459310cfac76cc34b7f1ec8bf0 | hits docs/design/AD-034_ADDENDUM_23_a_check_limit_is_computed_from_its_recorded_passes_with_a_look_before_a_stop.md:31, docs/decisions/REGISTER.md:9
  - internal receipt: query "longest recorded passing duration" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits docs/decisions/REGISTER.md:9
  - internal receipt: query "longest recorded passing duration" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "longest recorded passing duration" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
  - internal receipt: query "longest recorded passing duration" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "longest recorded passing duration" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
  - internal receipt: query "longest recorded passing duration" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
  - internal receipt: query "longest recorded passing duration" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits none
  - internal receipt: query "longest recorded passing duration" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "longest recorded passing duration" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "longest recorded passing duration" | repo factory@de7d4ad6f3a9ae8cc9114f824a925033c22ae3a8 | hits docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:146, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:19, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:45, docs/se/strs.md:84
  - internal receipt: query "stale lease" | repo seldon@5844fd368aa953459310cfac76cc34b7f1ec8bf0 | hits docs/design/2026-09-16_cadence.md:182, handoffs/2026-11-03_desktop_sld1_close_sel008_to_sel024_the_factory_runs.md:19, docs/design/AD-037_erratum_02_the_disk_reservation_reads_every_look_and_live_launches_and_the_first_opt_in_cap_is_enforced.md:12, docs/design/AD-034_ADDENDUM_10_a_session_its_transport_cut_off_is_resumed_and_the_merge_projects_what_it_numbers.md:68, docs/design/AD-038_the_machine_reconciles_its_own_state.md:64, docs/design/AD-036_ADDENDUM_02_commit_hook.md:34, docs/decisions/REGISTER.md:9
  - internal receipt: query "stale lease" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits docs/design/2026-11-06_DN-058_the_bank_is_a_factory_unit_operation_grants_lanes_and_sleep.md:68, docs/EXTRACTION_DESIGN_SPEC.md:67, docs/decisions/REGISTER.md:9
  - internal receipt: query "stale lease" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "stale lease" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
  - internal receipt: query "stale lease" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "stale lease" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits docs/superpowers/plans/2026-08-01-control-plane-truth-metering.md:1333, docs/superpowers/plans/2026-08-01-control-plane-truth-metering.md:1425, handoffs/2026-08-08_switchboard-handoff-v2.md:30, docs/2026-07-04_federation_control_plane_DESIGN_CONTRACT.md:210, handoffs/2026-08-08_switchboard-handoff.md:50, handoffs/2026-08-05_handoff-post-metering-hardening-addendum1.md:56
  - internal receipt: query "stale lease" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits cross_project/synthesis/G4_operations.md:577#sha256=450610d40d9a
  - internal receipt: query "stale lease" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits none
  - internal receipt: query "stale lease" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "stale lease" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "stale lease" | repo factory@de7d4ad6f3a9ae8cc9114f824a925033c22ae3a8 | hits docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:179, docs/gaps.md:6, docs/decisions/REGISTER.md:9
- The family is R40's (AD-036 ADDENDUM 22, register record `seldon:AD-036-R40`). Amendment 23.1 keys R38's work on
  the same set R40 judges: the base read with every addendum and erratum, at each member's current sha256.
  - internal receipt: query "note family verdict" | repo seldon@374171b757fcb53b08f0d2cdde46cd588e965a94 | hits docs/decisions/register/00489_seldon-ad-036-r40_accept.yaml:1, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:1, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:63, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:3, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:14, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:89, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:49, docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md:34, docs/decisions/REGISTER.md:9, docs/decisions/REGISTER.md:589
  - internal receipt: query "note family verdict" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits docs/decisions/register/00990_squiddy-r-211_accept.yaml:1, docs/EXTRACTION_DESIGN_SPEC.md:38, docs/decisions/REGISTER.md:9
  - internal receipt: query "note family verdict" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "note family verdict" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
  - internal receipt: query "note family verdict" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "note family verdict" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
  - internal receipt: query "note family verdict" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
  - internal receipt: query "note family verdict" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits docs/decisions/REGISTER.md:10
  - internal receipt: query "note family verdict" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "note family verdict" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "note family verdict" | repo factory@763f43851cd2eeb43a1d2af8b661cb362bc823f9 | hits docs/gaps.md:6
- No ruling in the line bounds a registration's verify:
  - internal receipt: query "registration verify timeout" | repo seldon@374171b757fcb53b08f0d2cdde46cd588e965a94 | hits docs/decisions/REGISTER.md:9
  - internal receipt: query "registration verify timeout" | repo squiddy@41a6d695316a3b2a718ba815d5c4a58509847e69 | hits docs/decisions/REGISTER.md:9
  - internal receipt: query "registration verify timeout" | repo ai-readiness-kg@5e408ae6e3db53cf1fdcda80909b38741de7ea25 | hits none
  - internal receipt: query "registration verify timeout" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
  - internal receipt: query "registration verify timeout" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
  - internal receipt: query "registration verify timeout" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
  - internal receipt: query "registration verify timeout" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
  - internal receipt: query "registration verify timeout" | repo hazbrief-mcp@1ccaf4ef2eacc9baa76fe7d8ebec5fb330612164 | hits docs/decisions/REGISTER.md:10
  - internal receipt: query "registration verify timeout" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
  - internal receipt: query "registration verify timeout" | repo critical-thinking-ai@6e7ca637ab2a1b702d200c8e1ba2526545d73677 | hits none
  - internal receipt: query "registration verify timeout" | repo factory@763f43851cd2eeb43a1d2af8b661cb362bc823f9 | hits none

### External

- Bounded retry, then escalate. DSPy Assertions (arXiv 2312.13382) is held in the shared library: "the current retry
  count r is less than the maxi-mum allowed retries R, the pipeline transitions to a retry". R38's bound is that R. A
  stalled filing counts as one of R's tries (amendment 23.2); otherwise a try that never runs would hold the count
  below R forever, and the escalation R38 promises would never come.
  - library receipt: query "bounded retry count then escalate" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b35:4887-5014, doc_rfc9162_1#b316:56481-56947, doc_rfc9162_1#b507:88408-88437, zhao2024expel#b32:12796-14005, zhao2024expel#b80:34266-34822, zhao2024expel#b65:28560-29186, doc_omg_kerml_1#b3074:568399-568581, doc_omg_kerml_1#b3260:598698-598816, doc_omg_kerml_1#b3639:691751-691941, doc_omg_sysml_v2_1#b1019:389084-389314, doc_omg_sysml_v2_1#b3964:871263-871385, doc_omg_sysml_v2_1#b935:369443-369664, amodei2016concrete#b186:92518-92628, amodei2016concrete#b106:57956-59099, amodei2016concrete#b81:44084-44441, xiong2026alma#b450:182606-184760, xiong2026alma#b266:96056-96538, xiong2026alma#b191:75478-76019, li2024selfroute#b47:16334-16833, li2024selfroute#b51:17766-18238, li2024selfroute#b14:3635-3968, doc_premis_3_0_1#b437:138919-138959, doc_premis_3_0_1#b443:139662-141289, doc_premis_3_0_1#b717:326719-327187, doc_argondigital_verification_methods_1#b100:12566-12595, zhang2026rlm#b234:120716-121057, zhang2026rlm#b276:136155-136711, zhang2026rlm#b231:119482-120040, lehman2020creativity#b102:48709-49666, lehman2020creativity#b101:48046-48707, lehman2020creativity#b78:29114-30200, arxiv_2104_03986#b106:44808-45044, arxiv_2104_03986#b49:19582-20890, arxiv_2104_03986#b186:69453-69763, doc_sw_sphinx_needs_2#b466:35278-35339, liu2024lostmiddle#b184:58230-58347, liu2024lostmiddle#b101:35765-37173, liu2024lostmiddle#b95:33533-34449, doc_sw_autoresearch_1#b31:6743-7048, gotel1994traceability#b86:29804-30103, gotel1994traceability#b77:28205-28456, chen2023chatgpt#b65:28424-28793, chen2023chatgpt#b60:26377-27577, chen2023chatgpt#b20:9980-10857, doc_nasa_swe_072_1#b189:24312-24517, doc_sw_sphinx_needs_1#b2271:44361-44498
  - library receipt: query "bounded retry count then escalate" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-02-22_arXiv_2506_13356#p10:184:840-878, lesson:2026-02-22_arXiv_2506_13356#p10:174:284-318, lesson:2026-02-22_arXiv_2506_13356#p9:164:3401-3464, lesson:2026-02-22_arXiv_2312_13382#p4:69:4546-4902, lesson:2026-02-22_arXiv_2312_13382#p5:82:387-691, lesson:2026-02-22_arXiv_2312_13382#p5:83:693-896, lesson:2026-02-22_arXiv_2508_02621#p16:363:1241-1288, lesson:2026-02-22_arXiv_2508_02621#p16:358:647-719, lesson:2026-02-22_arXiv_2508_02621#p23:514:3483-3826, lesson:2026-03-01_arXiv_2602_23258#p23:489:1614-1648, lesson:2026-03-01_arXiv_2602_23258#p3:82:3666-3717, lesson:2026-03-01_arXiv_2602_23258#p21:460:1853-1917, lesson:2026-06-16_arXiv_2606_15474#p12:203:0-164, lesson:2026-06-16_arXiv_2606_15474#p18:357:2709-2748, lesson:2026-06-16_arXiv_2606_15474#p18:360:2842-2885, lesson:2026-02-22_arXiv_2504_11001#p5:58:1465-1496, lesson:2026-02-22_arXiv_2504_11001#p5:59:1498-1765, lesson:2026-02-22_arXiv_2504_11001#p5:57:1437-1463, lesson:2026-02-22_arXiv_2507_21046#p41:542:3265-3291, lesson:2026-02-22_arXiv_2507_21046#p38:455:587-599, lesson:2026-02-22_arXiv_2507_21046#p42:565:674-934, lesson:2026-02-22_arXiv_2311_05772#p14:234:548-573, lesson:2026-02-22_arXiv_2311_05772#p9:162:1255-1575, lesson:2026-02-22_arXiv_2506_01341#p5:154:3147-3368, lesson:2026-02-22_arXiv_2501_11733#p4:71:182-201, lesson:2026-02-22_arXiv_2501_11733#p16:273:66-980, lesson:2026-02-22_arXiv_2501_11733#p14:263:522-721, lesson:2026-02-22_arXiv_2505_24726#p1:1:40-63, lesson:2026-02-22_arXiv_2505_24726#p3:25:2117-2141, lesson:2026-02-22_arXiv_2508_14040#p20:303:528-1155, lesson:2026-02-22_arXiv_2508_14040#p8:157:2834-3921, lesson:2026-02-26_arXiv_2602_14740#p8:92:10-639, lesson:2026-02-26_arXiv_2602_14740#p13:178:2464-2592, lesson:2026-02-26_arXiv_2602_14740#p41:610:2491-3467, dynsteer2026#p18:382:135-424, dynsteer2026#p5:64:1166-1212, dynsteer2026#p6:118:816-881, lesson:2026-02-22_arXiv_2510_16724#p25:441:3269-3292, lesson:2026-02-22_arXiv_2510_16724#p10:235:22-332, lesson:2026-02-22_arXiv_2010_03768#p16:348:188-1364, lesson:2026-03-17_arXiv_2601_10338#p21:573:5016-5090, lesson:2026-03-17_arXiv_2601_10338#p22:615:4232-4259, lesson:2026-03-17_arXiv_2601_10338#p10:257:366-400, lesson:2026-02-22_arXiv_2504_09037#p50:553:3244-3403, lesson:2026-03-29_arXiv_2411_15594#p55:713:1224-1395, lesson:2026-02-22_arXiv_2409_12917#p10:286:1967-3304, lesson:2026-02-22_arXiv_2409_12917#p23:463:162-210, lesson:2026-02-22_arXiv_2409_12917#p10:256:182-973
- A failure to answer in time is transient, not a verdict. RFC 9162 (held in seldon-biblio, row `doc_rfc9162_1#b316`): "Clients
  SHOULD treat 500 Internal Server Error and 503 Service Unavailable responses as transient failures and MAY retry the
  same request without modification at a later date." Amendment 23.5 follows that. A verify past the bound records
  nothing: no verdict, and in particular no FAIL. The note stays without a verdict, so the hold stands, and R38's
  verdict work makes the later try.
  - library receipt: query "idempotency key prevents a duplicate request on retry" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_rfc9162_1#b316:56481-56947, doc_rfc9162_1#b619:114672-114949, doc_rfc9162_1#b222:36934-37001, doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b35:4887-5014, liu2024lostmiddle#b71:21978-22357, liu2024lostmiddle#b84:27734-28073, liu2024lostmiddle#b22:6084-7032, arxiv_2104_03986#b49:19582-20890, arxiv_2104_03986#b56:22436-23009, arxiv_2104_03986#b173:65599-66159, liang2026skillnet#b349:130796-131155, liang2026skillnet#b353:132759-133164, liang2026skillnet#b196:85617-86184, doc_premis_3_0_1#b476:185579-186114, doc_premis_3_0_1#b184:66191-66601, doc_premis_3_0_1#b813:373435-374425, ilyas2022saga#b180:71429-71661, ilyas2022saga#b129:46402-47039, ilyas2022saga#b67:20534-21059, zhao2024expel#b32:12796-14005, zhao2024expel#b201:63857-64960, zhao2024expel#b80:34266-34822, doc_omg_kerml_1#b5102:800489-801083, doc_omg_kerml_1#b3641:692044-692625, doc_omg_kerml_1#b1278:393479-393985, doc_sw_openfasttrace_ug_reference_input_format_support#b9:1038-1166, doc_who_trs1033_annex4_1#b1834:497161-497346, doc_who_trs1033_annex4_1#b2385:651237-651250, doc_who_trs1033_annex4_1#b2401:655719-655732, doc_sw_sphinx_needs_1#b1088:20342-20375, yu2026multiagentmemory#b73:13846-14106, yu2026multiagentmemory#b44:6212-6701, yu2026multiagentmemory#b40:5318-5572, doc_nasa_swe_072_1#b249:38769-39127, doc_nasa_swe_072_1#b400:64882-65903, doc_nasa_swe_072_1#b164:22014-22210, doc_omg_sysml_v2_1#b2697:682008-682150, doc_omg_sysml_v2_1#b935:369443-369664, doc_omg_sysml_v2_1#b6121:1028822-1028994, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b30:7467-7769, xiong2026alma#b343:107079-107745, xiong2026alma#b44:24819-25155, doc_sw_sphinx_needs_2#b565:51156-51249, doc_omg_reqif_1_2_1#b1175:111951-111964, doc_omg_reqif_1_2_1#b1671:133747-133984, doc_omg_reqif_1_2_1#b159:49635-50075, li2024selfroute#b73:25040-25783, li2024selfroute#b14:3635-3968, li2024selfroute#b47:16334-16833
  - library receipt: query "idempotency key prevents a duplicate request on retry" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-05-09_10_1145_3805621_3807648#p12:244:1214-1718, lesson:2026-05-09_10_1145_3805621_3807648#p2:22:0-2514, lesson:2026-05-09_10_1145_3805621_3807648#p5:132:3869-3948, lesson:2026-02-22_arXiv_2506_01341#p5:154:3147-3368, lesson:2026-02-22_arXiv_2312_13382#p4:69:4546-4902, lesson:2026-02-22_arXiv_2312_13382#p11:160:2019-2333, lesson:2026-02-22_arXiv_2312_13382#p5:82:387-691, lesson:2026-02-01_arXiv_2204_02311#p82:1412:601-692, lesson:2026-02-22_arXiv_2506_13356#p10:184:840-878, lesson:2026-02-22_arXiv_2506_13356#p10:174:284-318, lesson:2026-02-22_arXiv_2506_13356#p9:164:3401-3464, lesson:2026-02-22_arXiv_2311_05772#p14:234:548-573, lesson:2026-02-22_arXiv_2508_02621#p16:358:647-719, lesson:2026-02-22_arXiv_2508_02621#p16:363:1241-1288, lesson:2026-02-22_arXiv_2508_02621#p42:886:1400-1414, lesson:2026-02-12_arXiv_2602_08234#p17:388:1303-1456, lesson:2026-02-12_arXiv_2602_08234#p15:364:1656-2316, lesson:2026-03-01_arXiv_2602_23258#p4:124:2528-3109, lesson:2026-03-01_arXiv_2602_23258#p23:489:1614-1648, lesson:2026-03-01_arXiv_2602_23258#p3:82:3666-3717, lesson:2026-02-22_arXiv_2410_20285#p9:157:70-190, lesson:2026-02-22_arXiv_2410_20285#p19:269:591-1482, lesson:2026-02-22_arXiv_2410_20285#p22:295:1131-1157, lesson:2026-06-08_arXiv_2602_05708#p3:175:4860-5737, lesson:2026-06-08_arXiv_2602_05708#p3:172:3696-4369, lesson:2026-06-08_arXiv_2602_05708#p9:374:5862-6421, lesson:2026-02-22_arXiv_2505_24726#p1:1:40-63, lesson:2026-02-22_arXiv_2505_24726#p3:25:2117-2141, lesson:2026-02-22_arXiv_2505_24726#p3:21:0-463, lesson:2026-02-22_arXiv_2504_12679#p5:118:45-55, lesson:2026-02-22_arXiv_2504_12679#p3:55:820-848, lesson:2026-02-22_arXiv_2505_05428#p5:87:2788-3446, lesson:2026-02-22_arXiv_2505_05428#p5:99:4027-5689, lesson:2026-02-22_arXiv_2505_05428#p5:84:955-1594, lesson:2026-02-22_arXiv_2310_08560#p7:184:4600-5128, lesson:2026-02-22_arXiv_2310_08560#p7:181:3339-4016, lesson:2026-02-22_arXiv_2310_08560#p8:186:43-1635, lesson:2026-02-22_arXiv_2505_03209#p5:126:439-448, lesson:2026-02-22_arXiv_2505_03209#p5:125:408-437, lesson:2026-02-22_arXiv_2410_11782#p7:275:4551-4716, lesson:2026-02-22_arXiv_2503_01935#p35:659:1963-2111, lesson:2026-02-22_arXiv_2504_11001#p5:57:1437-1463, lesson:2026-02-22_arXiv_2504_11001#p5:58:1465-1496, lesson:2026-02-22_arXiv_2504_11001#p3:26:993-1437, lesson:2026-02-22_arXiv_2305_18323#p4:91:1123-1734, lesson:2026-02-22_arXiv_2305_18323#p12:234:62-768, lesson:2026-02-22_arXiv_2305_18323#p24:447:809-900
- The transactional outbox and idempotency keys. **From recall, not held; not relied on.** The pattern is to write a
  side effect and the record that it happened in one transaction (for example C. Richardson's "Transactional outbox"
  pattern; HTTP APIs' idempotency keys). Neither library graph holds it; the receipts below found only unrelated
  rows. Amendment 23.3 rests on arnold's idempotency gate (Internal) and on SEL-100's end-to-end test, not on this.
  - library receipt: query "transactional outbox pattern write the message and the state change in one transaction" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows zhang2026rlm#b28:10771-11058, zhang2026rlm#b246:124757-125065, zhang2026rlm#b248:125877-126206, doc_omg_sysml_v2_1#b1784:572214-572517, doc_omg_sysml_v2_1#b1083:402532-403262, doc_omg_sysml_v2_1#b4701:981432-981582, doc_premis_3_0_1#b923:404978-405378, doc_premis_3_0_1#b795:366817-367760, doc_premis_3_0_1#b157:57884-58614, doc_rfc9162_1#b181:29587-29712, doc_rfc9162_1#b465:83040-83290, doc_rfc9162_1#b437:78936-78990, doc_who_trs1033_annex4_1#b2329:632815-632978, doc_who_trs1033_annex4_1#b782:267396-267485, doc_who_trs1033_annex4_1#b1788:486092-486243, doc_omg_kerml_1#b5114:801763-802883, doc_omg_kerml_1#b1349:401201-401492, doc_omg_kerml_1#b5102:800489-801083, doc_sw_openfasttrace_ug_introduction_what_is_requirement_tracing#b8:1381-1618, amodei2016concrete#b33:15885-16224, amodei2016concrete#b87:46469-46592, amodei2016concrete#b126:75182-76015, doc_sw_autoresearch_1#b34:7361-7527, doc_sw_openfasttrace_ug_reference_oft_command_line#b12:751-784, doc_sw_openfasttrace_ug_reference_oft_command_line#b10:608-691, doc_w3c_prov_o_1#b2325:174024-174093, xiong2026alma#b422:134074-135322, xiong2026alma#b188:73984-74296, xiong2026alma#b343:107079-107745, ilyas2023growing#b69:23386-24570, doc_sw_doorstop_1#b62:1129-1155, ilyas2022saga#b80:26712-27039, ilyas2022saga#b71:22992-23359, nygard2011adr#b30:1901-1919, doc_sw_sphinx_needs_2#b488:40175-40338, zhuge2024agentjudge#b336:88504-88556, zhuge2024agentjudge#b172:50064-50348, doc_rfc8493_1#b248:40907-41260, yu2026multiagentmemory#b44:6212-6701, yu2026multiagentmemory#b49:7664-8528
  - library receipt: query "transactional outbox pattern write the message and the state change in one transaction" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-02-22_arXiv_2510_24168#p14:341:663-734, lesson:2026-02-22_arXiv_2510_24168#p10:261:2476-3145, lesson:2026-02-22_arXiv_2510_24168#p10:268:5794-6294, lesson:2026-02-22_arXiv_2506_10387#p19:442:1888-2296, lesson:2026-02-22_arXiv_2506_10387#p19:445:2774-2902, lesson:2026-02-22_arXiv_2310_08740#p3:33:3127-3887, lesson:2026-02-22_arXiv_2310_08740#p5:86:3642-4014, lesson:2026-08-25_arXiv_2606_08317#p14:300:2311-2414, lesson:2026-08-25_arXiv_2606_08317#p12:252:3220-3282, lesson:2026-08-25_arXiv_2606_08317#p15:329:5465-5850, lesson:2026-03-21_arXiv_2511_14777#p3:32:3656-4087, lesson:2026-03-21_arXiv_2511_14777#p2:22:3154-3473, lesson:2026-03-21_arXiv_2511_14777#p2:20:2648-2989, lesson:2026-05-09_arXiv_2603_01254#p7:90:99-438, lesson:2026-05-09_arXiv_2603_01254#p3:26:1227-2097, lesson:2026-02-22_arXiv_2508_15144#p22:473:3075-3792, lesson:2026-02-22_arXiv_2508_15144#p22:476:4072-4573, lesson:2026-02-22_arXiv_2508_15144#p23:493:1991-2365, lesson:2026-02-22_arXiv_2306_07863#p8:165:3337-4388, lesson:2026-02-22_arXiv_2306_07863#p23:500:119-619, lesson:2026-02-22_arXiv_2306_07863#p5:93:1396-2447, lesson:2026-02-22_arXiv_2505_23762#p16:392:560-842, lesson:2025-12-30_arXiv_2504_02441#p30:359:2853-3354, lesson:2025-12-30_arXiv_2504_02441#p33:385:265-455, lesson:2026-02-22_arXiv_2310_15127#p17:218:2475-2486, lesson:2026-02-22_arXiv_2310_15127#p9:83:355-370, lesson:2026-02-22_arXiv_2502_18836#p2:34:5860-6372, lesson:2026-02-22_arXiv_2508_04903#p4:147:4312-4702, lesson:2026-02-22_arXiv_2503_11664#p18:536:3259-4101, lesson:2026-02-22_arXiv_2503_11664#p12:396:2100-2273, lesson:2026-04-12_arXiv_2403_05530#p144:2050:535-664, lesson:2026-05-09_10_1145_3805621_3807648#p4:103:4351-4918, lesson:2026-05-09_10_1145_3805621_3807648#p2:22:0-2514, lesson:2026-05-09_10_1145_3805621_3807648#p12:244:1214-1718, lesson:2026-02-22_arXiv_2407_16741#p4:76:337-423, lesson:2026-02-22_arXiv_2407_16741#p4:81:639-711, lesson:2026-02-22_arXiv_2407_16741#p4:80:556-637, lesson:2026-02-22_arXiv_2505_05428#p4:82:4686-5940, lesson:2026-02-22_arXiv_2505_05428#p5:84:955-1594, lesson:2026-02-22_arXiv_2505_05428#p7:187:1463-2418, lesson:2026-02-22_arXiv_2401_06532#p26:402:1162-1179, lesson:2026-02-22_arXiv_2507_21206#p6:71:611-634, lesson:2026-02-22_arXiv_2507_21206#p40:454:415-453, lesson:2026-02-22_arXiv_2507_21206#p40:450:262-303
- A thread cannot be stopped from outside. **From recall, not held; not relied on.** Python's `threading` module
  documentation says a thread cannot be killed from outside, and that daemon threads are abandoned at interpreter exit.
  Neither graph holds it. Amendment 23.5 rests on `_bounded`'s test, which blocks the verify and asserts the
  registration returns and records nothing, not on the documentation.
  - library receipt: query "thread timeout join cannot stop a thread" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_omg_sysml_v2_1#b877:353850-354064, doc_omg_sysml_v2_1#b936:369666-369740, doc_omg_sysml_v2_1#b5769:1016150-1016193, doc_rfc9162_1#b102:19251-19341, doc_rfc9162_1#b299:51703-51811, doc_rfc9162_1#b129:22879-22969, liu2024lostmiddle#b109:39482-39655, doc_sw_sphinx_needs_2#b366:22155-22565, zhang2026rlm#b280:137380-137890, zhang2026rlm#b117:52407-52570, zhang2026rlm#b31:11456-11642, doc_omg_kerml_1#b3965:728003-728148, doc_omg_kerml_1#b5204:805531-805683, doc_omg_kerml_1#b5206:805709-805861, xiong2026alma#b435:153178-154810, xiong2026alma#b317:102866-102977, xiong2026alma#b266:96056-96538, doc_who_trs1033_annex4_1#b949:300491-300599, doc_who_trs1033_annex4_1#b1568:424676-424756, doc_who_trs1033_annex4_1#b1570:424893-425050, doc_w3c_prov_o_1#b1936:153840-154004, arxiv_2104_03986#b186:69453-69763, arxiv_2104_03986#b180:67834-68150, arxiv_2104_03986#b223:81336-81641, doc_sw_sphinx_needs_1#b1082:20140-20192, niosh_hierarchy_of_controls#b59:5381-5450, aaai_v40i44_41105#b46:14874-15636, aaai_v40i44_41105#b41:13272-13523, aaai_v40i44_41105#b11:3156-3725, doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b62:7527-7600, li2024selfroute#b159:45487-45564, li2024selfroute#b165:47037-47203, li2024selfroute#b119:36568-36756, gotel1994traceability#b93:30874-30978, gotel1994traceability#b88:30291-30468, gotel1994traceability#b128:43942-44506, arxiv_2406_14325#b126:67956-68140, doc_sw_cog_1#b39:5226-5470, clark2014micropublications#b35:6613-6787, clark2014micropublications#b419:98019-98583, clark2014micropublications#b300:71654-72442, doc_omg_reqif_1_2_1#b301:71421-71604, doc_omg_reqif_1_2_1#b415:82244-82456, doc_omg_reqif_1_2_1#b1642:129937-130138
  - library receipt: query "thread timeout join cannot stop a thread" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-03-17_arXiv_2601_10338#p18:453:4787-4833, lesson:2026-03-17_arXiv_2601_10338#p8:227:4420-4431, lesson:2026-02-22_arXiv_2406_12373#p23:364:637-926, lesson:2026-02-22_arXiv_2406_12373#p23:367:966-1051, lesson:2026-02-22_arXiv_2406_12373#p23:385:1789-1993, lesson:2026-08-25_arXiv_2403_19546#p20:362:795-844, lesson:2026-08-25_arXiv_2403_19546#p20:348:147-389, lesson:2026-02-22_arXiv_2506_07639#p5:188:194-309, lesson:2026-02-22_arXiv_2506_07639#p5:202:482-892, lesson:2026-02-22_arXiv_2409_00135#p12:164:3184-3246, lesson:2026-02-22_arXiv_2508_15144#p23:489:906-963, lesson:2026-02-22_arXiv_2508_15144#p23:492:1828-1989, lesson:2026-02-22_arXiv_2508_15144#p23:493:1991-2365, lesson:2026-02-22_arXiv_2410_10762#p17:353:1940-1991, lesson:2026-02-22_arXiv_2410_10762#p17:345:1477-1610, lesson:2026-02-22_arXiv_2410_10762#p17:348:1683-1769, lesson:2026-02-22_arXiv_2507_21035#p36:580:2364-2944, lesson:2026-02-22_arXiv_2507_21035#p36:581:2946-3387, lesson:2026-08-25_arXiv_2512_03541#p13:135:105-215, lesson:2026-08-25_arXiv_2512_03541#p13:141:2088-2177, lesson:2026-03-17_arXiv_2602_12670#p35:638:321-466, lesson:2026-03-17_arXiv_2602_12670#p35:639:468-510, lesson:2026-03-17_arXiv_2602_12670#p35:636:204-267, lesson:2026-02-21_arXiv_2305_16291#p26:438:999-1359, lesson:2026-02-21_arXiv_2305_16291#p25:405:0-85, lesson:2026-02-21_arXiv_2305_16291#p28:480:211-401, lesson:2026-02-22_arXiv_2505_08638#p20:284:1475-1534, lesson:2026-03-25_arXiv_1508_07909#p4:54:410-444, lesson:2026-03-25_arXiv_1508_07909#p4:52:306-340, lesson:2026-04-12_arXiv_2407_08608#p3:59:2533-2670, lesson:2026-04-12_arXiv_2407_08608#p14:297:3384-3501, lesson:2026-04-12_arXiv_2407_08608#p3:58:2063-2531, lesson:2026-02-22_arXiv_2504_15228#p14:233:995-1384, lesson:2026-02-22_arXiv_2504_15228#p8:148:570-1105, lesson:2026-02-22_arXiv_2504_15228#p14:245:3725-3928, lesson:2026-01-23_arXiv_2601_08815#p16:196:1697-1776, lesson:2026-01-23_arXiv_2601_08815#p5:40:2789-2812, lesson:2026-01-23_arXiv_2601_08815#p16:194:714-1312, lesson:2026-02-22_arXiv_2411_03284#p4:78:523-1161, lesson:2026-02-22_arXiv_2411_03284#p8:158:2222-3289, lesson:2026-02-22_arXiv_2411_03284#p3:56:3836-4688, lesson:2026-04-06_arXiv_2410_21680#p12:492:5548-6108, lesson:2026-04-06_arXiv_2410_21680#p5:74:3610-3617, lesson:2026-04-06_arXiv_2410_21680#p13:494:808-1912, lesson:2026-02-22_arXiv_2507_21206#p33:372:2544-3088, lesson:2026-04-13_arXiv_2507_15330#p4:59:1295-1305, lesson:2026-04-13_arXiv_2507_15330#p4:61:1392-1788, lesson:2026-04-13_arXiv_2507_15330#p7:104:251-655
- Leases that expire when a worker stops making progress. **From recall, not held; not relied on.** This is the
  general form of a stall (a lease or heartbeat timeout; for example, Gray and Cheriton's leases, 1989). Neither graph
  holds it, and amendment 23.2 is not justified by it.
  - library receipt: query "lease expires when a worker stops making progress" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_rfc9162_1#b297:51141-51521, doc_rfc9162_1#b301:52280-52540, doc_rfc9162_1#b300:51813-52278, doc_premis_3_0_1#b681:300300-301123, doc_premis_3_0_1#b719:327812-328630, doc_premis_3_0_1#b703:316047-316867, doc_sw_sphinx_needs_1#b2167:38563-38629, niosh_hierarchy_of_controls#b23:1485-1570, doc_omg_sysml_v2_1#b893:359817-360137, doc_omg_sysml_v2_1#b1028:390720-390971, doc_omg_sysml_v2_1#b3680:806128-806444, nasa_oig_ig_12_012#b147:46798-47647, nasa_oig_ig_12_012#b26:8058-8668, nasa_oig_ig_12_012#b149:47963-48444, doc_w3c_prov_o_1#b231:24948-25349, doc_nasa_swe_072_1#b4:132-163, doc_nasa_swe_072_1#b386:61603-61811, doc_nasa_swe_072_1#b291:47119-47274, doc_sw_sphinx_needs_2#b201:11409-11507, doc_who_trs1033_annex4_1#b1983:516431-516528, doc_who_trs1033_annex4_1#b1999:521559-521884, doc_who_trs1033_annex4_1#b1261:351483-351949, xiong2026alma#b266:96056-96538, xiong2026alma#b166:67726-68025, xiong2026alma#b319:103092-103204, doc_omg_reqif_1_2_1#b16:1833-2919, doc_omg_reqif_1_2_1#b364:80279-80352, doc_omg_reqif_1_2_1#b361:79655-79906, zhuge2024agentjudge#b352:90928-91603, zhuge2024agentjudge#b342:88916-89155, zhuge2024agentjudge#b284:73590-73802, liang2026skillnet#b196:85617-86184, liang2026skillnet#b201:86509-87478, liang2026skillnet#b128:53089-53914, gotel1994traceability#b86:29804-30103, gotel1994traceability#b119:39765-39938, gotel1994traceability#b130:44523-45011, doc_sw_autoresearch_1#b2:206-229, zhao2024expel#b217:66424-66464, zhao2024expel#b156:52100-52270, zhao2024expel#b199:63400-63811, nygard2011adr#b27:1214-1519, doc_omg_kerml_1#b6294:924561-924668, doc_omg_kerml_1#b4643:773897-774049, doc_omg_kerml_1#b5083:797969-798072, doc_sw_openfasttrace_ug_introduction_why_do_i_need_requirement_tracing#b6:594-639
  - library receipt: query "lease expires when a worker stops making progress" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-02-22_arXiv_2505_22101#p5:106:189-350, lesson:2026-01-23_arXiv_2601_08815#p8:82:936-1826, lesson:2026-01-23_arXiv_2601_08815#p8:79:477-653, lesson:2026-01-23_arXiv_2601_08815#p8:80:655-910, lesson:2026-02-22_arXiv_2504_15228#p14:239:2814-2854, lesson:2026-02-22_arXiv_2504_15228#p14:233:995-1384, lesson:2026-02-22_arXiv_2504_15228#p14:235:1739-2620, lesson:2026-02-22_arXiv_2508_15144#p23:492:1828-1989, lesson:2026-02-22_arXiv_2508_15144#p23:493:1991-2365, lesson:2026-02-22_arXiv_2508_15144#p11:255:200-206, lesson:2026-08-25_arXiv_2409_03805#p5:156:433-439, lesson:2026-02-22_arXiv_2307_04721#p5:118:4104-4167, lesson:2026-02-22_arXiv_2310_02172#p4:52:0-144, lesson:2026-02-22_arXiv_2410_10762#p17:352:1827-1938, lesson:2026-02-22_arXiv_2410_12112#p28:372:1541-1601, lesson:2026-02-22_arXiv_2410_12112#p28:365:806-827, lesson:2026-02-22_arXiv_2410_12112#p28:362:66-448, lesson:2026-02-22_arXiv_2410_08164#p4:58:93-99, lesson:2026-02-22_arXiv_2410_08164#p5:85:648-913, lesson:2026-02-22_arXiv_2410_08164#p17:270:426-638, lesson:2026-02-22_arXiv_2502_05453#p394:6039:250-604, lesson:2026-02-22_arXiv_2502_05453#p400:6128:461-815, lesson:2026-02-22_arXiv_2502_05453#p405:6196:384-738, lesson:2026-02-22_arXiv_2305_18323#p2:38:1779-1793, lesson:2026-02-22_arXiv_2305_18323#p3:52:94-103, lesson:2026-02-22_arXiv_2305_18323#p23:430:599-1059, lesson:2026-02-22_arXiv_2501_12599#p8:208:3409-3423, lesson:2026-02-22_arXiv_2510_02387#p19:363:54-66, lesson:2026-02-22_arXiv_2510_02387#p19:368:117-131, lesson:2026-02-22_arXiv_2510_02387#p23:459:9-17, lesson:2026-03-17_arXiv_2207_01206#p18:321:551-1079, lesson:2026-02-22_arXiv_2407_19056#p5:92:519-1846, lesson:2026-02-22_arXiv_2406_12373#p23:378:1695-1722, lesson:2026-02-22_arXiv_2406_12373#p23:364:637-926, lesson:2026-02-22_arXiv_2406_12373#p23:367:966-1051, lesson:2026-02-22_arXiv_2510_12635#p11:283:2771-2813, lesson:2026-02-22_arXiv_2412_12119#p21:454:1330-1467, lesson:2026-02-22_arXiv_2508_21475#p16:241:0-144

## 3. Decisions

Each amendment is stated with the code that implements it and the test that holds it. The amendments to R38 are one
register event (`seldon decision amend seldon:AD-036-R38`) per clause they change. The amendment to R37 is one event.

- Amendment 23.1 to R38, its clause "one verdict task for each note c14 holds a candidate on": the note is the note's
  family (AD-036-R40). There is one filing per family, keyed by the family head (the base note an addendum or erratum
  belongs to, or the note itself) and `family_sha256`, and the filed task's Touches name every file of the family.
  - `family_sha256` is the head's own sha256 for a family of one, which keeps every key recorded before SEL-100 valid.
    Otherwise it is the sha256 of every member's path and sha256, so a change to any member is new bytes.
  - A filing that names the head, or any member c14 names on a held row, counts for the family. Filings recorded
    before SEL-100 name the member.
  - `max_filings_per_note`, `prior_art_work_refused` and `prior_art_work_exhausted` are read per family, the last two
    per family bytes.
  - Code: `verdict_work.held_notes`, `family_files`, `family_sha256`, `plan` (`names = {head, *members}`), `render`.
  - Tests: `test_sel100_two_held_members_of_one_family_are_one_held_entry`,
    `test_sel100_the_family_key_changes_when_any_member_changes`,
    `test_sel100_a_filing_recorded_for_a_member_counts_for_its_family`,
    `test_sel100_the_rendered_family_task_touches_every_file_of_the_family`,
    `test_sel095_verdict_work_reads_the_family_verdict`.
- Amendment 23.2 to R38, its clause "while a verdict task it filed for that note has not ended": a filed task still
  `proposed` or `blocked` (`STALL_STATES`) more than `dispatch.verdict_work.stalled_after_s` after it was filed has
  stalled, and it counts as an ended attempt.
  - It spends one try of `max_filings_per_note`. The next pass may file again, and at the cap
    `prior_art_work_exhausted` fires and lists the stalled filings in its `stalled` field.
  - "Filed" is the `prior_art_work_filed` event's timestamp, or the task's `created_at` for a filing read from the
    graph. `accepted` and `in_progress` never stall: they are being worked.
  - The default is 86,400 s. Its basis is SEL-100's: four times the slowest hand recovery in SEL-084's census, and far
    past one poll interval. **There is no measured basis for how long a verdict task legitimately stays proposed**,
    because none has been seen doing so.
  - The stalled task is not withdrawn or edited. It stays in the graph in its state, beside any new filing.
  - Code: `verdict_work.plan` (`stalled`), `STALL_STATES`, `STALLED_AFTER_S_DEFAULT`, `load_settings`; `act` passes
    `now` and the setting.
  - Tests: `test_sel100_a_filing_left_proposed_or_blocked_past_the_interval_counts_as_ended`,
    `test_sel100_a_filing_inside_the_interval_or_running_stays_open`,
    `test_sel100_the_new_keys_are_validated_with_defaults`.
- Amendment 23.3 to R38, its clause "through `seldon cc file`'s call": the filing is recorded in the write that
  registers it. That write is the filed task's own `artifact_created`, carrying `verdict_work_for` (the family head)
  and `verdict_work_sha256` (`family_sha256`), and `plan` reads those tasks back from the graph (`filings_in_graph`).
  - The `prior_art_work_filed` event is the audit line. The bound does not depend on it. When it fails to append after
    a filing, the failure is printed and the pass goes on.
  - A caller's property that registration sets itself is refused before anything is created.
  - Code: `verdict_work.act`, `PROP_FOR`, `PROP_SHA`; `filing.file_task` and `cc.register_task_file` (`properties=`,
    `_REGISTRATION_OWNED_PROPERTIES`); the dispatcher's `_verdict_work` reads `filings_in_graph`; `research.yaml`
    declares both properties.
  - Tests: `test_sel100_a_filing_in_the_graph_with_no_event_is_not_filed_again`,
    `test_sel100_act_records_the_filing_on_the_registration_and_survives_a_failed_emit`,
    `test_sel100_a_failed_filed_emit_files_nothing_more_on_the_next_pass` (end to end: real git, the real hook, real
    Neo4j).
- Amendment 23.4 to R38, its clause "with a Governing line that names AD-036": the filed task's Governing line names
  `seldon:AD-036`.
  - `prior_art.governing_notes` resolves an identifier qualified `<repository>:` only in the repository of that
    name (`returns.producer_name`, so a worktree resolves as its primary does). An unqualified identifier resolves as
    before.
  - A consumer with its own `AD-036_*.md` therefore cannot hold the verdict task, and seldon still resolves its own
    `seldon:AD-036`.
  - Code: `verdict_work.GOVERNING_REF`, `render`; `prior_art.governing_notes`.
  - Tests: `test_sel100_a_consumers_own_ad036_does_not_hold_the_verdict_task`,
    `test_sel100_seldon_still_resolves_its_own_qualified_ad036`.
- Amendment 23.5 to R37, its clause "registration runs that note's `seldon prior-art verify`, records the verdict and
  commits it with the registration": each family's verify is bounded by
  `dispatch.verdict_work.registration_verify_timeout_s`.
  - Past the bound, nothing is recorded for that family. Registration prints "not verified at registration", the hold
    stands, and the note stays without a verdict, which R38's verdict work files as `state: missing`.
  - The verify runs in a daemon thread joined with the bound. Python cannot stop it, so it runs on, and a CLI
    registration does not wait for it at exit. It may still append to the prior-art query log; the next pass's
    `commit_leftovers` commits those lines.
  - The default is 600 s. Its basis is SEL-089's 139 verifies: median 55 s, p95 211 s, max 326 s, none over 600 s.
    The one verify known to take longer rebuilt old library releases, and that case is left to the verdict task.
  - The verify still runs after every static refusal and before the two refusals that depend on it (`ledger_paths`
    and the registration commit). A registration either of those refuses has already recorded the verdict, and the
    next pass commits its lines. A verdict is a fact about the note's bytes, so it is not undone.
  - Code: `governing_commit._bounded`, `verify_missing(timeout_s=, say=)`; the call and its comment in
    `seldon/commands/cc.py`; `verdict_work.REGISTRATION_VERIFY_TIMEOUT_S_DEFAULT`, `load_settings`;
    `dispatch.load_dispatch_config`.
  - Tests: `test_sel100_registrations_verify_is_bounded_and_records_nothing_past_the_bound`,
    `test_sel100_registration_passes_its_configured_bound_to_the_verify`.
- Unchanged: no verdict is waived, c14's rule is unchanged, nothing is filed for a note c14 does not hold, no held
  task's file is edited, and nothing is refused that was not refused before.

## 4. What is left open

- A filing counts for its family only through a name the family's entry carries: the head, or a member c14 names on a
  held row now. A filing recorded before SEL-100 for a member that is no longer held, while another member of the same
  family is, does not count for the family. This is what the code does (`plan`'s `names`), and amendment 23.1 states
  it as such. Whether it should count every member of the family (`files`) is for a later task. The case needs a
  pre-SEL-100 filing for a family of more than one, which the line has not been seen to hold.
- In the same way, `prior_art_work_refused` and `prior_art_work_exhausted` events recorded before SEL-100 for a member
  of a family of more than one carry the member's own sha256, not `family_sha256`. They do not match the family's bytes.
  One more filing or escalation can follow for such a family.
- The registration bound applies to each family in turn. A task naming k held families can wait up to k × 600 s.
- The 600 s default is below DN-013's point to stop (2 × 326.4 s = 652.8 s on the same 139 runs), which seldon
  adopted for check limits as AD-034-R50. The cost of the bound here is a deferral, not a stop of finished work: the
  hold stands and R38 files the work. A verify between 600 s and 653 s would therefore cost a filed verdict task
  instead of a longer registration. None of the 139 recorded verifies fell in that range. Computing this bound from
  the recorded registration verifies, as AD-034-R50 does for checks, needs registration to record each verify's
  seconds, which it does not today.
- The stall interval stays a hand limit with no measured basis. When verdict tasks have run, the time each spent in
  `proposed` before launch is recordable from the graph. A computed staleness bound would then follow DN-013's form,
  although DN-013 itself leaves staleness bounds undecided.
- A stalled filing is left `proposed` beside its successor, so two verdict tasks for one family can both be
  registered and launchable. Whether the dispatcher should withdraw the stalled one when it files the next is not
  ruled here.
