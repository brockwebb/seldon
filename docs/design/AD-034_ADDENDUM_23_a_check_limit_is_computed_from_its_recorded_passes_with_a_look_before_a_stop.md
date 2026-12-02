# AD-034 ADDENDUM 23: a check's limit is computed from its category's recorded passes, with a look before a stop, and a check that wraps a longer ceiling is never cut below it

**Date:** 2026-12-02. **Status:** Accepted. Decided by SEL-095
(`cc_tasks/2026-12-01_sel_095_the_check_limit_is_computed_per_check_command_from_the_recorde.md`), filed by factory
FAC-159 from factory DN-013 sections 4 and 8 task 2 (on factory's main at `3f8ebd8`).
**Extends:** AD-034-R10 (the re-gate runs every `check:` of the task), AD-034-R11 (LOOP-001: a Stop round's
fingerprint), AD-034-R35 (SEL-041: the scoped gate in the Stop hook). **Reads, does not amend:** AD-037-R14 and R15
(a check's path and interpreter), AD-038-R27 as amended by AD-038 ADDENDUM 21 (a premise check's timeouts).
**Code:** `seldon/core/check_limits.py` (the category, the samples, the look, the stop, the nesting rule),
`seldon/core/stations.py` (`_run_watched`, the look loop; `stop_gate`), `seldon/commands/dispatch_worktree.py`
(`run_task_checks`, the re-gate), `seldon/commands/dispatch.py` (`_stop_hook_limit`, the hook's timeout).
**Tests:** `tests/test_sel095_check_limit.py`.

## 1. Why

`dispatch.stations.check_timeout_s` (1,800 s) was an assumption: "the longest single check ... is a full seldon
suite, about 15 minutes; twice that". It stopped squiddy's REVIEW-006-F1 three times on 2026-12-01. That task's check
is squiddy's kit pass (`python -m squiddy.kitpass record-pass --checkout .`). Of the kit ledger's 70 passing passes
(read 2026-12-02), 66 ran longer than 1,800 s; the median is 3,894 s and the longest 10,834 s. The kit pass has its
own ceiling of 10,800 s (`squiddy/kit.yaml` `wall_clock_ceiling_seconds`), six times the limit around it. So no task
whose check is a kit pass could pass the Stop gate, however healthy its work (factory FAC-153 finding 4, DN-013
section 2). DN-013 decides how a limit is computed; this addendum rules it for the check limit, the one limit that
blocks work now (DN-013 section 4.6, item 1).

Computed on the record as this task found it, the kit pass check's limit is: n = 70, SRTT 4,648 s, RTTVAR 1,400 s,
look 10,247 s, stop 21,668 s (2 x 10,834 s). That is DN-013 section 6's worked stop exactly. The nesting floor,
10,800 s, sits under it.

## 2. Rulings

- **AD-034-R50. Each `check:` the Stop gate or the re-gate runs has a computed limit: its category is the repository and the command with paths, ids, hashes and dates masked; its samples are the category's passing durations in the Stop-gate and re-gate records, in time order, and no stopped or timed-out run is a sample; its point to look is RFC 6298's timer over the samples (`SRTT + 4 RTTVAR`, alpha 1/8, beta 1/4, floor 1 s), or `check_timeout_s` with no sample; its point to stop is twice the longest sample at 20 samples or more, and below 20 the larger of `check_timeout_s` and twice the longest; the stop is never below the look, and it is doubled for each limit stop of the category since its last pass.**
  DN-013 sections 4.1, 4.2, 4.4 and 4.5. The doubling is RFC 6298 section 5.5 and 5.7, Karn's algorithm. A stopped
  run is never a sample. Without the doubling, a lasting slowdown would stop every run at the same bound, no run
  would pass, and the category could never pass again. The constants are named config,
  `dispatch.stations.check_limit` (`check_limits.CHECK_LIMIT_DEFAULTS`), each with its basis. `check_timeout_s` stays
  as the hand limit a command with no recorded pass starts from.
- **AD-034-R51. A check whose command runs work with its own declared ceiling (`dispatch.stations.check_limit.nested_ceilings`; the default names squiddy's kit pass and `squiddy/kit.yaml` `wall_clock_ceiling_seconds`) is never stopped below that ceiling, and that work's own ledger of passing runs, read only, adds samples to the check's category, except a run one of the check's own samples spans; a ceiling that cannot be read is recorded on the limit, never ignored.**
  DN-013 section 4.4, nesting. The basis is arithmetic: a limit around a kit pass that is below the kit pass's own
  ceiling stops work the kit pass would still let run. REVIEW-006 is its record. The ledger is DN-013 section 4.6's
  second source for a kit pass. A run that both records hold is counted once.
- **AD-034-R52. The Stop hook's timeout is never below the sum of the computed stops of every `check:` of the task and the scoped gate's timeout when the project declares slices; where `stop_gate_timeout_s` is below that sum, the launch raises the hook's timeout to it and records `stop_hook_limit_raised` with the configured value, the sum and the reason.**
  DN-013 section 4.4, applied one level up. `stop_gate_timeout_s` was "two `check_timeout_s`" by assumption. The
  scoped gate's own timeout is unchanged (it is derived from `stop_gate_timeout_s` as before). The sum is reckoned at
  launch, over every Part's checks, so it bounds whatever subset the session declares complete.
- **AD-034-R53. At a check's point to look the runner reads its signs of life (its process alive, and the age and text of its last output line) and appends a `limit_look` row; a check alive whose last output line is younger than its gap stop is kept, the next look after twice the previous wait, until its point to stop, where it is stopped (`limit_stop`); one with no output line for its gap stop or longer is stopped as a hang (`limit_hang`); until a check's gaps are recorded its gap stop is its point to stop; the end of a check that had a look appends a `limit_outcome` row (`passed`, `failed` or `stopped`, with its seconds and its longest gap); and a stop is a failed check carrying `limit_reason`, whose fingerprint is its reason and category.**
  DN-013 sections 4.3 and 4.4: a look is a row (a ticket, in SRE's terms), and only a stop acts. The rows carry DN-013
  section 4.3's fields, so a reader can tell a hang from a slow pass. The fingerprint is LOOP-001's (AD-034-R11):
  the hand limit's tail was the constant "timed out after N s", so two rounds that hit it repeated. A stop's tail
  carries its seconds and its output so far, so the fingerprint is taken over what the stop says instead. The
  outcome row's `max_gap_s` is the record DN-013's gap stop (2 x the longest gap) waits for. The re-gate records
  such a stop as `check_failed`, as it records any failing check.

## 3. Prior art

### External

All held by factory and read for DN-013 (its prior-art section gives the held copies). No web search or fetch was
made for this addendum.

- **RFC 6298, "Computing TCP's Retransmission Timer"** (`rfc6298`): section 2 (SRTT, RTTVAR, `RTO <- SRTT + max (G,
  K*RTTVAR)` "where K = 4", alpha 1/8, beta 1/4, the 1 s floor), section 3 (Karn: samples "MUST NOT be made using
  segments that were retransmitted"), section 5.5 (`RTO <- RTO * 2`) and 5.7 (the backed-off value is kept until a
  valid sample). **Adopted** as the point to look, the sample rule, the back-off between looks and the stop's
  doubling (R50, R53).
- **Berndt, Baltes and Bach 2024, "Taming Timeout Flakiness: An Empirical Study of SAP HANA"**
  (`berndt2024timeoutflakiness`): "the new max duration cannot be larger than twice the value of the highest
  previous execution time" (p. 6), and the cold start after a change (p. 10). **Adopted** as the point to stop and as
  a new category key for a changed command (R50).
- **Hayashibara et al. 2004, the φ accrual failure detector** (`hayashibara2004phi`). **Adopted** through DN-013:
  staged actions and suspicion from the gap since the last sign of progress (R53). **Declined:** the φ computation
  (DN-013 section 3).
- **Ewaschuk, "Monitoring Distributed Systems", SRE book ch. 6** (`sre2016monitoring`). **Adopted** through DN-013:
  a look is a ticket, a row; it never pages (R53).

- library receipt: query "retransmission timeout computed from round trip time samples smoothed mean and variance" | graph factory/factory-kg | release factory_kg_graph_20261202_fac169_2026-12-02.json sha256:30b64c5abbc8473e2e4901b645ef8b5ee782047be80801111964bc89c738cd84 | rows rfc6298#b23:4283-4551, rfc6298#b103:16885-17100, rfc6298#b105:17313-17550, jacobson1988congavoid#b11:2151-2191, jacobson1988congavoid#b167:46887-47473, jacobson1988congavoid#b56:12940-13228, hayashibara2004phi#b137:34752-35398, hayashibara2004phi#b127:32247-32501, hayashibara2004phi#b95:27561-27767, berndt2024timeoutflakiness#b82:25836-26241, berndt2024timeoutflakiness#b127:40361-40973, berndt2024timeoutflakiness#b90:28557-29147, rec_ai_readiness_kg_cb644d654590#b6:1736-1834, rec_hazbrief_mcp_87c55bee1a82#b67:9302-9510, kelley1959critical#b195:54878-54993, kelley1959critical#b196:54995-55243, rec_claude_ai_export_8349ad3b75e5#b1079:131550-131638, rec_claude_ai_export_8349ad3b75e5#b1018:127645-127685, rec_arnold_552ba09d93a7#b150:32048-32280, rec_arnold_552ba09d93a7#b148:31953-32030, rec_claude_ai_export_57333a3778de#b196:30169-30190, rec_claude_ai_export_e6c5f9867953#b632:82714-82736, rec_claude_ai_export_e6c5f9867953#b662:85215-85237, rec_claude_ai_export_0e2146c837f8#b2407:309496-309540, rec_claude_ai_export_0e2146c837f8#b2403:309312-309363, rec_claude_ai_export_0e2146c837f8#b2316:301235-301282, rec_claude_ai_export_3ed231a50308#b119:7303-7346, rec_claude_ai_export_3ed231a50308#b1030:120733-120775, rec_claude_ai_export_3ed231a50308#b133:8039-8104, rec_arnold_4566f9c0db3a#b24:4992-5297, rec_claude_ai_export_7032a216bbc8#b290:42806-42834, rec_claude_ai_export_7032a216bbc8#b257:39142-39216, rec_claude_ai_export_acb88bcb2585#b75:10283-10313, rec_ai_readiness_kg_5e096a5f9357#b55:8401-8545, rec_ai_readiness_kg_1e8d3c0f92a8#b47:15346-15807, rec_icsp_notebook_527e586d8b57#b115:29575-29640, rec_claude_ai_export_d89958a5c173#b245:34188-34231
- library receipt: query "test timeout no larger than twice the highest previous execution time" | graph factory/factory-kg | release factory_kg_graph_20261202_fac169_2026-12-02.json sha256:30b64c5abbc8473e2e4901b645ef8b5ee782047be80801111964bc89c738cd84 | rows berndt2024timeoutflakiness#b92:29299-29756, berndt2024timeoutflakiness#b125:39506-40162, berndt2024timeoutflakiness#b27:7928-8961, hayashibara2004phi#b41:12772-13116, hayashibara2004phi#b68:19590-20210, gligoric2015phd#b408:156374-157011, gligoric2015phd#b184:52195-52777, gligoric2015phd#b257:84299-85119, elbaum2014cirts#b115:46051-46629, elbaum2014cirts#b125:49433-50851, elbaum2014cirts#b132:53264-53646, rec_arnold_4566f9c0db3a#b24:4992-5297, rec_claude_ai_export_87715e02b189#b1356:184468-184588, rec_claude_ai_export_e066b9f575d7#b242:82741-83208, rec_claude_ai_export_e066b9f575d7#b151:56512-56775, rec_hazbrief_mcp_44441c3d5389#b47:16193-16668, rec_arnold_c185b42db084#b74:13842-14060, rec_claude_ai_export_00c235a8988a#b2301:307223-308432, rec_claude_ai_export_223395a63aad#b82:17231-18440, rec_claude_ai_export_40288489b997#b165:36266-36310, rec_claude_ai_export_1aaceda10db8#b768:56083-56147, rec_squiddy_cb5c735491a3#b65:12965-13301, rec_squiddy_01949753a152#b8:3404-3738, rec_claude_ai_export_0c9e2f0b4b81#b160:25729-25845, rec_claude_ai_export_0c9e2f0b4b81#b61:10492-10526, rec_claude_ai_export_0c9e2f0b4b81#b206:29208-29258, rec_claude_ai_export_7a6be77cbb04#b345:83897-83977, bell2015electrictest#b101:50399-51059, bell2015electrictest#b55:26509-26998, bell2015electrictest#b54:25636-26507, rec_factory_41fb2456f9ec#b152:16324-16484, rec_factory_41fb2456f9ec#b84:9387-9522, rec_squiddy_4234d0394d01#b27:7530-7708

### Internal

- **factory DN-013** (`/Users/brock/GitHub/factory/docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md`,
  sections 2, 4, 6 and 8; `docs/evidence/fac159/worked_stops.md`). **This addendum implements it** for the check
  limit. It departs from DN-013 in one place: the stop is doubled per limit stop since the category's last pass (R50).
  DN-013 does not decide what follows a stopped run. RFC 6298 section 5.7, which DN-013 adopts for the look, decides
  it for the timer.
- **SEL-094** (AD-037-R21's records): each check row's `started_at`, `ended_at` and load fields. R51's "a run one of
  the check's own samples spans" reads them.
- **LOOP-001** (AD-034-R11): the no-progress rule, kept for a limit stop by R53's fingerprint.
- **SEL-070 and SEL-072** (AD-038-R27, ADDENDUM 21): a premise check's timeout is a wait counted per pass. That rule
  reads `check_timeout_s`, and premises keep it (section 4).

- internal receipt: query "time limit computed from recorded durations point to look" | repo seldon@94e575b9c8f5bc03fd4c0f83856a63d7caeb3032 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo squiddy@aca6a632253855fd1a28b806cbc75cb61098ccb9 | hits docs/decisions/REGISTER.md:9
- internal receipt: query "time limit computed from recorded durations point to look" | repo ai-readiness-kg@e4ddbd649bff839cd3e9213d2d30ca2366119075 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo arnold@fc20c7de9824d9f7d6b6a0455343601415ae3115 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo icsp_notebook@d0713525374767e62247ba6dd1f158b738cdf082 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo hazbrief-mcp@1cb018821a6bfbfcaac41ae5718d9860e49ff16f | hits docs/decisions/REGISTER.md:10
- internal receipt: query "time limit computed from recorded durations point to look" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo critical-thinking-ai@8b071bca9b4c5906bd2dc4be7593469cc1ca9049 | hits none
- internal receipt: query "time limit computed from recorded durations point to look" | repo factory@9e1135e811db74dfa141cfbfa39c30caf66f0c28 | hits docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:1, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:19, docs/se/strs.md:84
- internal receipt: query "check_timeout_s" | repo seldon@94e575b9c8f5bc03fd4c0f83856a63d7caeb3032 | hits docs/design/AD-038_ADDENDUM_21_a_premise_check_that_times_out_waits_until_it_has_timed_out_three_passes_running.md:15, handoffs/2026-11-24_desktop_sld2_final_gate_work_not_yet_on_main_and_what_the_thread_got_wrong.md:30
- internal receipt: query "check_timeout_s" | repo squiddy@aca6a632253855fd1a28b806cbc75cb61098ccb9 | hits none
- internal receipt: query "check_timeout_s" | repo ai-readiness-kg@e4ddbd649bff839cd3e9213d2d30ca2366119075 | hits none
- internal receipt: query "check_timeout_s" | repo arnold@fc20c7de9824d9f7d6b6a0455343601415ae3115 | hits none
- internal receipt: query "check_timeout_s" | repo icsp_notebook@d0713525374767e62247ba6dd1f158b738cdf082 | hits none
- internal receipt: query "check_timeout_s" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "check_timeout_s" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "check_timeout_s" | repo hazbrief-mcp@1cb018821a6bfbfcaac41ae5718d9860e49ff16f | hits CLAUDE.md:128
- internal receipt: query "check_timeout_s" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
- internal receipt: query "check_timeout_s" | repo critical-thinking-ai@8b071bca9b4c5906bd2dc4be7593469cc1ca9049 | hits none
- internal receipt: query "check_timeout_s" | repo factory@9e1135e811db74dfa141cfbfa39c30caf66f0c28 | hits docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:385, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:372, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:146, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:265, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:354, docs/design/2026-12-01_DN-013_time_limits_are_computed_from_recorded_durations_with_a_point_to_look_and_a_point_to_stop.md:45

## 4. What this does not change

- **Other limits.** Gate timeouts, test waits, lock timeouts and session limits are unchanged. They wait for
  SEL-094's records and their own tasks (DN-013 section 4.6).
- **Premise and first-article checks.** These run under `check_timeout_s` as before. Premise timeouts are counted by
  AD-038-R27's own rule, and neither kind is a Stop-gate or re-gate sample.
- **Squiddy.** Nothing in squiddy is written. Its `kit.yaml` and its ledger are read only. A squiddy `seldon.yaml` may
  override `check_limit.nested_ceilings`, and none needs to.
- **No look pages anyone.** A look is a row. FAC-StRS-081's root-cause trigger reads repeated
  `limit_look:<category>:<verdict>` kinds, and that trigger is factory's to build.
