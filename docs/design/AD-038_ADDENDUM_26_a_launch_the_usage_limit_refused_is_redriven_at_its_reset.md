# AD-038 ADDENDUM 26: a launch the usage limit refused is redriven at its reset, and no launch goes into a refused limit

**Date:** 2026-12-09. **Status:** Accepted. Implemented by SEL-155
(`cc_tasks/2026-12-06_SEL-155_a_launch_the_weekly_usage_limit_refused_is_redriven_by_the_dispatcher.md`), authored by
factory OODA-329 (its change 5). The operator may override it afterwards.
**Answers:** seldon filing `b274a116`
(`cc_tasks/2026-12-05_filing_from_factory_a_launch_the_weekly_usage_limit_refuses_is_blocked_and_nothing_relaunches_it_at_the_reset.md`),
filed by factory OODA-307.
**Extends:** AD-038-R2 (the dispatcher redrives its own stops) with one more stop, as AD-034-R21 extended it with
`interrupted`. **New:** AD-038-R53, AD-038-R54.
**Code:** `seldon/core/usage_limit.py` (new: `read_stream`, `classify`, `due`, `record_path`, `remember`,
`in_force`); `seldon/core/redrive.py` (`AUTO_REDRIVE_REASONS`, `TIMED_REASONS`, `_time_has_come`);
`seldon/core/finish_rule.py` (`classify_finish`'s step 5a, the `usage_limit()` reader);
`seldon/commands/dispatch_worktree.py` (`finish_session` passes the reader and records the refusal,
`_remember_usage_limit`, `OUTCOMES`, the block label, and `pass_parallel`'s automatic redrive and hold); `seldon/commands/dispatch.py` (`_usage_limit_holds`,
`USAGE_LIMIT_DETAIL`, `_record_outcome(usage_limit=)`); `seldon/commands/dispatch_lane.py` (the lane launch's hold);
`seldon/core/interruption.py` (`resume_plan` passes over a refused launch).
**Tests:** `tests/test_usage_limit_stop_is_redriven_at_its_reset.py` (10) and the rule's own in
`tests/test_finish_rule.py` (3). Red first on main's code:
`docs/evidence/usage_limit_stop/red_before_fix.txt`.

## 1. Evidence

The week's allowance ran out at about 01:04Z on 2026-12-05 and reset at 02:00Z. Every session launched in that hour
wrote, in its first lines, `{"type":"rate_limit_event","rate_limit_info":{"status":"rejected","resetsAt":1796436000,
"rateLimitType":"seven_day","overageStatus":"rejected",...}}`, then the CLI's synthetic turn "You've hit your weekly
limit · resets 9pm (America/New_York)", and exited 1 within about six seconds. `resetsAt` 1796436000 is
2026-12-05T02:00:00Z. SEL-147's launch is the fixture: `dispatch_finished` af9df3d0 at 01:53:06Z, exit 1, 3.2 s,
served null, recorded `session_failed` (`docs/evidence/usage_limit_stop/sel147_finish_record.txt`); its log lines 23
to 25 are `tests/fixtures/usage_limit_stop/sel147_refused_launch.jsonl`.

`interruption.classify` does not class this stop, since the transport answered. It fell to `session_failed`, which
`AUTO_REDRIVE_REASONS` does not hold. At least 29 launches in four repositories were blocked. Nothing relaunched them
at 02:00Z, and a Desktop thread redrove 21 of them by hand at 02:06Z to 02:07Z. Each refused launch also took a slot,
a worktree, a claim and a block. factory's check-in that reads blocks filed an OODA for each one, and those launched
into the refused limit as well (OODA-282 to OODA-289).

Reading the code for this task found a second defect. The parallel pass (`dispatch_worktree.pass_parallel`) never
called the automatic redrive, because only the serial `_pass` did (since FRICTION-001). seldon has run the parallel
pass since SEL-181 (2026-12-08, `max_parallel: 2`). Since then no stop that AD-038-R2, AD-034-R21 or AD-038-R8 says
the dispatcher answers itself has been answered in seldon. The parallel pass now runs it at the serial pass's point.
This is an erratum to the code, not a new ruling: R2 was never limited to the serial pass.

## 2. Prior art

### Internal

- AD-034-R21 (SEL-040) classes a session its transport cut off as `interrupted` and redrives it once a probe says the
  API answers. This is the same kind of stop with a better signal: the stream states the reset time, so no probe is
  needed. Its resume count (AD-034-R22) is kept for work that was cut off. A refused launch did no work, so it does
  not count as a resume.
  - internal receipt: query "interrupted probe redrive" | repo seldon@bbf1d5f22be8068ffdb4cb2af63e189f32d6e882 | hits docs/design/AD-034_ADDENDUM_10_a_session_its_transport_cut_off_is_resumed_and_the_merge_projects_what_it_numbers.md:3, docs/design/AD-034_ADDENDUM_10_a_session_its_transport_cut_off_is_resumed_and_the_merge_projects_what_it_numbers.md:68, docs/decisions/register/00359_seldon-ad-034-r23_accept.yaml:1, docs/decisions/REGISTER.md:9
  - internal receipt: query "AUTO_REDRIVE_REASONS" | repo seldon@bbf1d5f22be8068ffdb4cb2af63e189f32d6e882 | hits docs/decisions/register/00365_seldon-ad-034-r25_accept.yaml:1, docs/design/AD-034_ADDENDUM_11_a_stopped_session_is_never_merged_and_the_round_cannot_refuse_itself.md:80
- squiddy DN-042 ADDENDUM 01 (the quota pause) already applies `Retry-After` inside one job. A model call the account's
  quota refused waits for the time the CLI states, then asks again, bounded by `max_waits`. This ruling applies the
  same rule one level up, to the dispatcher's launches.
  - internal receipt: query "Retry-After" | repo squiddy@66354f1252c754f255ac9a9743fbd5d3dbdd1815 | hits docs/design/2026-10-27_DN-042_ADDENDUM_01_graph_scoped_approval_and_the_quota_pause.md:86, docs/HV-003_delivery_report.md:100, docs/design/2026-10-27_DN-042_ADDENDUM_01_graph_scoped_approval_and_the_quota_pause.md:93, docs/S-005_delivery_report.md:181
- factory DN-004 (the bank) already reads the newest `rate_limit_event` from session streams as the account's state,
  for the share of the week used. Read, not adopted. The bank estimates an allowance; this ruling needs only the refusal
  and its reset, which the stream states outright.
  - internal receipt: query "rate_limit_event" | repo factory@b8e5f287a34522f381439de3af9579b3f4085baa | hits docs/2026-12-01_burn_plan_to_friday.md:43, docs/design/2026-11-27_DN-004_ADDENDUM_01_the_coordinator_resizes_what_it_set_inside_what_is_left_and_the_operators_authority_is_checked_not_flagged.md:49, docs/2026-12-01_burn_plan_to_friday.md:20, handoffs/2026-12-06_FCT-15_factory_is_at_one_lane_on_his_word_the_library_is_named_and_its_door_built_the_dirty_tree_and_the_unread_usage_have_causes_and_seldon_is_where_the_work_waits.md:318, docs/2026-11-29_burn_plan_to_tuesday_noon.md:91, handoffs/2026-12-06_FCT-15_factory_is_at_one_lane_on_his_word_the_library_is_named_and_its_door_built_the_dirty_tree_and_the_unread_usage_have_causes_and_seldon_is_where_the_work_waits.md:15, docs/2026-11-29_burn_plan_to_tuesday_noon.md:51, docs/design/2026-11-29_DN-009_what_fct9_settled_spend_root_cause_parallel_work_and_what_the_after_action_found.md:13, docs/design/2026-11-26_DN-004_the_bank_issues_grants_and_one_cost_manager_enforces_them_locally.md:30, docs/gaps.md:6

### External

Cited from memory: this task's Network line is `none`, and the library holds no source on it (the search below
returned no HTTP specification on retrying).

  - library receipt: query "retry after a rate limit refusal at the time the server states" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_rfc9162_1#b316:56481-56947, doc_rfc9162_1#b190:31562-31801, doc_rfc9162_1#b492:87004-87177, doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b35:4887-5014, chen2023chatgpt#b65:28424-28793, chen2023chatgpt#b68:29427-30093, chen2023chatgpt#b59:25740-26375, doc_omg_sysml_v2_1#b1002:384893-385403, doc_omg_sysml_v2_1#b5887:1020598-1020623, doc_omg_sysml_v2_1#b1000:384335-384532, aaai_v40i44_41105#b33:9851-10513, aaai_v40i44_41105#b46:14874-15636, aaai_v40i44_41105#b22:7317-7700, doc_sw_sphinx_needs_1#b2254:43040-43452, zhao2024expel#b32:12796-14005, zhao2024expel#b80:34266-34822, zhao2024expel#b201:63857-64960, zhuge2024agentjudge#b335:88457-88502, zhuge2024agentjudge#b381:109021-109466, zhuge2024agentjudge#b375:107429-107639, doc_omg_kerml_1#b5350:810401-810479, doc_omg_kerml_1#b5321:809265-809441, doc_omg_kerml_1#b5102:800489-801083, li2024selfroute#b46:16000-16332, li2024selfroute#b14:3635-3968, li2024selfroute#b62:20677-20999, doc_sw_strictdoc_1#b119:2752-2781, doc_who_trs1033_annex4_1#b1572:425220-426083, doc_who_trs1033_annex4_1#b1118:322511-322560, doc_who_trs1033_annex4_1#b1018:308626-308929, arxiv_2406_14325#b115:62816-63838, arxiv_2406_14325#b188:80546-80759, doc_sw_openfasttrace_ug_tool_support_tools_for_authoring_oft_documents#b6:1931-1961, doc_sw_openfasttrace_ug_tool_support_tools_for_authoring_oft_documents#b22:3083-3161, doc_sw_openfasttrace_ug_tool_support_tools_for_authoring_oft_documents#b21:2988-3082, doc_sw_autoresearch_1#b31:6743-7048, doc_sw_autoresearch_1#b24:4365-4975, zhang2026rlm#b63:29325-29788, zhang2026rlm#b259:128360-128907, zhang2026rlm#b179:97726-98107, doc_nasa_swe_072_1#b762:124000-124013, doc_nasa_swe_072_1#b353:56478-56600, doc_nasa_swe_072_1#b350:56219-56290, nygard2011adr#b63:7407-7422, gotel1994traceability#b86:29804-30103, gotel1994traceability#b77:28205-28456, liang2026skillnet#b358:135272-136250, liang2026skillnet#b186:80218-80944, liang2026skillnet#b196:85617-86184
  - library receipt: query "retry after a rate limit refusal at the time the server states" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-03-01_arXiv_2602_23258#p3:82:3666-3717, lesson:2026-03-01_arXiv_2602_23258#p23:489:1614-1648, lesson:2026-03-01_arXiv_2602_23258#p21:460:1853-1917, lesson:2026-02-22_arXiv_2312_13382#p11:160:2019-2333, lesson:2026-02-22_arXiv_2312_13382#p4:69:4546-4902, lesson:2026-02-22_arXiv_2312_13382#p5:82:387-691, lesson:2026-02-22_arXiv_2506_13356#p10:174:284-318, lesson:2026-02-22_arXiv_2506_13356#p10:184:840-878, lesson:2026-02-22_arXiv_2506_13356#p5:55:928-1080, lesson:2026-02-22_arXiv_2311_05772#p14:234:548-573, lesson:2026-04-12_arXiv_2407_21783#p43:652:1797-1843, lesson:2026-04-12_arXiv_2407_21783#p45:699:33-51, lesson:2026-04-12_arXiv_2407_21783#p50:788:394-775, lesson:2026-02-22_arXiv_2403_19267#p21:263:1020-1211, lesson:2026-02-22_arXiv_2403_19267#p21:264:1213-1484, lesson:2026-02-22_arXiv_2403_19267#p22:277:2266-2512, lesson:2026-02-22_arXiv_2506_04178#p40:630:326-537, lesson:2026-02-22_arXiv_2506_04178#p40:629:177-324, lesson:2026-02-22_arXiv_2506_04178#p40:632:863-2068, lesson:2026-02-22_arXiv_2506_01341#p5:154:3147-3368, lesson:2026-02-22_arXiv_2508_07999#p14:261:3603-4032, lesson:2026-02-22_arXiv_2508_07999#p5:72:388-445, lesson:2026-02-22_arXiv_2510_08240#p7:172:53-71, lesson:2026-02-22_arXiv_2510_08240#p18:323:1146-1259, lesson:2026-02-22_arXiv_2510_08240#p6:162:3576-3936, lesson:2026-02-22_arXiv_2508_02621#p16:358:647-719, lesson:2026-02-22_arXiv_2508_02621#p23:514:3483-3826, lesson:2026-02-22_arXiv_2508_02621#p16:363:1241-1288, lesson:2026-05-09_arXiv_2602_22302#p30:497:617-982, lesson:2026-05-09_arXiv_2602_22302#p40:687:461-2174, lesson:2026-05-09_arXiv_2602_22302#p35:580:2566-3145, lesson:2026-02-22_arXiv_2504_11001#p5:57:1437-1463, lesson:2026-02-22_arXiv_2504_11001#p5:58:1465-1496, lesson:2026-02-22_arXiv_2504_11001#p2:14:0-926, lesson:2026-04-12_arXiv_2303_08774#p80:1107:220-360, lesson:2026-04-12_arXiv_2303_08774#p80:1112:1274-2534, lesson:2026-04-12_arXiv_2303_08774#p62:912:616-2347, lesson:2026-02-22_arXiv_2507_21046#p45:630:2983-3057, lesson:2026-02-22_arXiv_2507_21046#p40:516:1859-2259, lesson:2026-02-22_arXiv_2507_21046#p41:542:3265-3291, lesson:2026-02-22_arXiv_2601_12538#p22:254:2640-3955, lesson:2026-02-22_arXiv_2601_12538#p21:242:45-514, lesson:2026-02-26_arXiv_2602_14740#p35:501:967-987, lesson:2026-02-26_arXiv_2602_14740#p35:505:2035-2055, lesson:2026-02-26_arXiv_2602_14740#p35:509:3101-3121, lesson:2026-03-17_arXiv_2601_21557#p44:736:112-367, lesson:2026-02-22_arXiv_2410_10762#p17:356:2017-2062, lesson:2026-02-22_arXiv_2501_07813#p21:419:4233-4362, lesson:2026-02-22_arXiv_2501_07813#p30:549:1841-1864, lesson:2026-02-22_arXiv_2501_07813#p31:573:1517-1544

- **RFC 6585 section 4 (429 Too Many Requests)** and **RFC 9110 section 10.2.3 (`Retry-After`)**: a server that
  refuses a request for its rate may say how long the client ought to wait before a follow-up request. Adopted in both
  directions. The refused launch is retried at the stated time and is not treated as the session's failure (R53). No
  request is sent while the stated time is ahead (R54), because a launch then would be refused the same way.
- **Amazon SQS dead-letter redrive** (AD-038-R2's basis): a dead-lettered message is moved back to its queue, not
  re-issued. Kept: the redrive walks the same task back to `accepted`.

## 3. Rulings

- **AD-038-R53. A dispatched session whose stream carries a `rate_limit_event` with `rate_limit_info.status: rejected` and a `resetsAt`, and that exited non-zero with no model turn, no served model and no committed RESULT, is finished `usage_limit` (its outcome, its `failure` and its block reason), with the refused limit's type and `resets_at` recorded on the finish; `usage_limit` is an automatic redrive reason that is due only at or after that `resets_at`, redriven once per stop, and is not one of AD-034-R22's resumes.**
  This extends AD-038-R2: the refusal is the account's, not the session's, which did no work. The relaunch is fresh.
  When the refused launch was itself a resume of an interrupted session, the launch after the reset resumes that
  session's kept tree (`interruption.resume_plan` passes over the refused launch). Only `rate_limit_info.status` is
  read. `overageStatus` reads `rejected` on every event of an account with overage disabled, an `allowed_warning`
  included. A session that met the limit after doing work keeps the finish it had. `session_failed` itself stays out
  of `AUTO_REDRIVE_REASONS`.
- **AD-038-R54. The refused limit a finish reads is recorded once per machine, in `usage_limit.json` beside the model registry's `refresh.holds_dir`, and while its `resets_at` is ahead no dispatcher pass on the machine (serial, parallel or coordination lane) launches a session; the pass records `refused` with detail `usage_limit` and the limit's type and reset time in `.seldon/dispatch_last_pass.json`.**
  Every repository's dispatcher launches the same CLI under the same account, so one refusal is a fact for all of
  them. The record sits beside the run holds that every dispatcher already reads (AD-035-R13), in the directory the
  CLI is installed in, and not in any one repository's `.seldon/`. A newer refusal replaces the record unless one
  still in force resets later. A record that cannot be read holds nothing and is printed every pass it lasts. A
  launch into the limit is then classed and redriven by R53, which costs one launch. A hold on a file nobody can read
  could stop dispatch for good. This is a standing condition, so it writes no event (DN-006 decision 7).

## 4. What is not changed

The spend ceiling, the band, and the per-task resume count (AD-034-R22) are unchanged. Tasks blocked
`session_failed` by the limit of 2026-12-05 keep that reason and are not reclassed. Their finishes predate the
classification.
