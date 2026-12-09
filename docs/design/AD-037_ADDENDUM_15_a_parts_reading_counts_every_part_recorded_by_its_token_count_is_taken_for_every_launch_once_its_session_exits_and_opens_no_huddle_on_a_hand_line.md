# AD-037 ADDENDUM 15: a Part's reading counts every Part recorded by its token count, is taken for every launch once its session exits, and opens no huddle on a hand line

**Date:** 2026-12-09. **Status:** Accepted. Implemented by SEL-204
(`cc_tasks/2026-12-09_SEL-204_a_parts_cpi_reading_counts_every_part_recorded_by_that_token_count_is_taken_for_every_launch_and_opens_no_huddle_on_the_hand_line.md`),
filed by DIAG-003 from `docs/evidence/diag003/`.
**Amends:** AD-037-R6 (c): what earned value counts, when the reading is taken, and the huddle at CPI below 0.8.
**Reads, does not amend:** AD-037-R8 (the chart), AD-032 FC-10, FC-15 and FC-29; SEL-158 and its two addenda (the
launch's spend look). New ruling AD-037-R36.
**Code:** `seldon/core/stations.py` (`cpi`, `inspect(..., exited)`, `WITHDRAWN_KEYS`); `seldon/commands/dispatch_stations.py`
(`inspect_after_exit`); `seldon/commands/dispatch.py` (`_run`); `seldon.yaml` `dispatch.stations`.
**Tests:** `tests/test_sel204_a_part_reading_counts_what_is_recorded_and_is_taken_for_every_launch.py`.
**Evidence:** `docs/evidence/sel204/` (`prior_art.md`, `hypothesis.md`, `replay.py`, `replay.md`).

## 1. Observed

DIAG-003 read every `part_complete`, `milestone` and `huddle` in the nine registered event stores:

- **The reading was wrong for a Part recorded with others.** The station divided the shares of only the Parts written
  before a record by the session's whole token count. FAC-163's session wrote A, B and C within six seconds at 499,414
  of 1,500,000 tokens: A read 0.60 and opened a huddle, C read 3.00. Of 204 groups of two or more Part records of one
  launch at one token count, 196 got more than one CPI (`docs/evidence/sel204/hypothesis.md`).
- **A first Part carried the launch.** Tokens at a launch's first Part record: median about 132,000, never under
  42,844; a first Part planned at 131,000 tokens or less read below 0.8 in 46 of 77 cases.
- **The reading was taken by timing.** Since FRICTION-002 a milestone waits for a `stop_gate` record, and the holder
  inspected only every `poll_interval_s` (300 s) while the session ran: 76 of 1,463 launches with a Part record have a
  milestone. All five cpi huddles since FRICTION-002 were written within seconds of the Stop gate's last record or
  after the finish, and none is closed.

## 2. Cause

Earned value and actual cost were read at different instants (actual at the status date, earned over the Parts
written earlier in the file), and the reading was taken only if a 300-second tick happened to fall between the
session's Stop gate and its exit. The hand line 0.8 then opened a huddle no session was left to answer.

## 3. Prior art

`docs/evidence/sel204/prior_art.md` reads each source on (a) when earned value is read, (b) who explains a variance
and when, (c) a hand limit against a computed one.

### Internal

- AD-037-R6 (c) and R8; AD-032 FC-10 and FC-15 (Shewhart 1931, Montgomery 2020, as AD-032 cites them); SEL-158, its
  ADDENDUM 01 (parameters from the measured spread) and ADDENDUM 02 ("monitoring only", "Add no new detector");
  DIAG-003's RESULT and evidence.
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo seldon@be759b91f9ddf0862f4f6f6c3a30dfeab7f43a5d | hits docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md:215, docs/decisions/register/00256_seldon-ad-037-r6_accept.yaml:1
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo squiddy@66354f1252c754f255ac9a9743fbd5d3dbdd1815 | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo icsp_notebook@071c20bb39993c3ea251021b897f67b9ea6a0850 | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo hazbrief-mcp@9970cd554b6e317f817302f63c674d84ed47fa3b | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo critical-thinking-ai@f1c7998c4077bea06da84c826ed0b94bb66aa4d6 | hits none
- internal receipt: query "CPI huddle milestone part_complete earned value" | repo factory@19853cfcda2ca7e55c570bc988975d0b642cb834 | hits none

### External

- graph receipt: query "earned value cost performance index stability status date variance analysis" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_w3c_prov_o_1#b2547:182791-182931, liu2024lostmiddle#b58:17974-18308, liu2024lostmiddle#b188:59398-59845, liu2024lostmiddle#b196:61229-61928, xiong2026alma#b100:48468-48730, xiong2026alma#b31:19906-20601, xiong2026alma#b197:77333-77602, ilyas2022saga#b115:41008-41331, ilyas2022saga#b241:84764-85144, ilyas2022saga#b202:76331-76589, amodei2016concrete#b102:55047-56140, amodei2016concrete#b261:104351-104523, amodei2016concrete#b153:87457-87599, doc_omg_reqif_1_2_1#b339:77211-77586, doc_omg_reqif_1_2_1#b493:85542-85747, doc_omg_reqif_1_2_1#b337:76738-77036, doc_premis_3_0_1#b673:295469-295954, doc_premis_3_0_1#b55:24757-25730, doc_premis_3_0_1#b60:26845-27417, chen2023chatgpt#b10:3979-4454, chen2023chatgpt#b105:41113-41459, chen2023chatgpt#b104:40809-41111, zhuge2024agentjudge#b114:35763-35780, zhuge2024agentjudge#b68:15561-16249, zhuge2024agentjudge#b80:21630-22314, han2017checklists#b71:27524-28300, han2017checklists#b124:45369-45590, zhang2026rlm#b278:136902-136950, zhang2026rlm#b279:136952-137378, zhang2026rlm#b246:124757-125065, doc_nasa_swe_072_1#b320:51176-51396, doc_nasa_swe_072_1#b301:48880-49037, doc_nasa_swe_072_1#b569:98594-98620, doc_who_trs1033_annex4_1#b1096:320658-320936, doc_who_trs1033_annex4_1#b1353:372608-373783, doc_who_trs1033_annex4_1#b1330:367326-367480, doc_omg_kerml_1#b4983:790480-790621, doc_omg_kerml_1#b4814:780484-780656, doc_omg_kerml_1#b4854:782687-783059, doc_sw_sphinx_needs_1#b2167:38563-38629, li2024selfroute#b59:19857-19959, li2024selfroute#b13:3145-3633, li2024selfroute#b100:32750-32926, doc_rfc9162_1#b531:92261-92413, doc_rfc9162_1#b98:18934-19118, doc_rfc9162_1#b195:32963-33047, arxiv_2104_03986#b200:73652-73990, arxiv_2104_03986#b220:80329-80662, arxiv_2104_03986#b47:19143-19572, doc_omg_sysml_v2_1#b1288:450452-450535, doc_omg_sysml_v2_1#b3941:866230-866796, doc_omg_sysml_v2_1#b4155:913049-913303, lehman2020creativity#b227:104912-105124, lehman2020creativity#b314:118965-119066, lehman2020creativity#b66:22647-23229
- graph receipt: query "earned value cost performance index stability status date variance analysis" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-05-09_arXiv_2602_22302#p65:1129:1422-1625, lesson:2026-05-09_arXiv_2602_22302#p12:185:2608-3163, lesson:2026-05-09_arXiv_2602_22302#p36:591:2141-2682, lesson:2026-04-13_arXiv_2601_04170#p3:34:2449-2595, lesson:2026-04-13_arXiv_2601_04170#p6:79:866-1153, lesson:2026-02-22_arXiv_2601_03192#p13:362:2649-2890, lesson:2026-02-22_arXiv_2601_03192#p15:391:0-1111, lesson:2026-02-22_arXiv_2601_03192#p13:347:0-142, lesson:2026-02-11_10_17016_feds_2025_044#p34:269:860-1014, lesson:2026-02-11_10_17016_feds_2025_044#p33:240:132-2329, lesson:2026-02-11_10_17016_feds_2025_044#p40:410:178-613, lesson:2026-02-22_arXiv_2506_07398#p20:457:0-580, lesson:2026-02-22_arXiv_2506_07398#p8:254:159-312, lesson:2026-02-22_arXiv_2505_24876#p30:706:0-150, lesson:2026-02-22_arXiv_2505_24876#p30:719:1625-1657, lesson:2026-02-22_arXiv_2505_24876#p31:724:46-155, lesson:2026-02-22_arXiv_2404_04667#p85:1052:1035-1157, lesson:2026-02-22_arXiv_2404_04667#p87:1101:1735-1859, lesson:2026-02-22_arXiv_2404_04667#p87:1092:626-787, lesson:2026-02-11_arXiv_2504_14765#p23:191:25-915, lesson:2026-02-11_arXiv_2504_14765#p28:241:361-1075, lesson:2026-02-11_arXiv_2504_14765#p32:273:78-468, lesson:2026-02-22_arXiv_2503_07459#p5:45:2547-2572, lesson:2026-02-22_arXiv_2503_07459#p22:302:122-943, uda2025pairwisejudge#p6:243:265-498, uda2025pairwisejudge#p5:229:4023-4705, lesson:2026-02-22_arXiv_2311_13743#p8:149:4387-5082, lesson:2026-02-22_arXiv_2311_13743#p18:302:1751-1899, lesson:2026-02-22_arXiv_2311_13743#p19:313:1168-2921, lesson:2026-07-09_arXiv_2602_06448#p25:1011:94-131, lesson:2026-02-22_arXiv_2502_16069#p17:223:2363-2521, lesson:2026-02-22_arXiv_2502_16069#p17:218:788-1160, lesson:2026-02-22_arXiv_2502_16069#p7:44:652-728, lesson:2026-03-01_arXiv_2602_23330#p4:99:3199-4002, lesson:2026-03-01_arXiv_2602_23330#p4:98:2840-3197, lesson:2026-03-01_arXiv_2602_23330#p11:295:903-1311, lesson:2026-02-22_arXiv_2405_20309#p16:273:867-986, lesson:2026-02-22_arXiv_2405_20309#p17:305:1681-1801, lesson:2026-02-22_arXiv_2510_06217#p20:347:2456-2707, lesson:2026-06-20_arXiv_2603_27277#p4:79:3878-3913, lesson:2026-02-22_arXiv_2508_02621#p23:512:3249-3423, lesson:2026-02-22_arXiv_2411_03284#p7:126:0-116, lesson:2026-02-01_arXiv_2601_05732#p7:286:713-736

The graph arms hold no earned-value text (`prior_art.md`). AD-037 holds the web receipt for PMI 2003.

### Named, not held (requires verification)

The task's Network is `none`; nothing was fetched.

- **ANSI/EIA-748 earned value management**: earned value is the budget of all work complete by a status date,
  compared with the actual cost through the same date; variances past the program's thresholds are explained by the
  manager responsible for the work at each reporting period. Adopted for (a); (b) as far as a session that has exited
  can be asked (section 5).
- **Christensen and Heise 1993, cumulative CPI stability**: the cumulative CPI of a contract is not a stable estimate
  before the work is about 20% complete. With a launch's reading-in charged to its first Part, an early Part's reading
  is the unstable one; it is not read against a line.

## 4. Options

- **Chosen: status-date earned value, one reading per launch after exit, no Part-level huddle.** Each piece is what
  the sources say (`prior_art.md`).
- **Keep the 0.8 line with the status-date rule.** Rejected: 115 Part readings still fall below it over the window
  (`hypothesis.md`), the line has no measured basis by R6 (c)'s own words, and its condition for replacement (10
  tasks charted) is met 139 times over.
- **A Part-level line computed from the record (XmR over Part readings).** Rejected: a first Part carries the launch's
  reading-in and a last Part the whole, so Part readings are not one rational subgroup; limits over them would mix
  two processes. FC-15's unit is the job.
- **A job-level control-limit huddle (FC-10 on FC-15's chart).** Not built: the job's spend signal is SEL-158's
  `spend_estimate_passed`, a parameter of the record, and SEL-158 ADDENDUM 02 forbids a new detector and leaves
  where a further signal goes to the operator's future design.
- **Take the reading in the Stop hook.** Rejected: the hook runs before the session may end and may refuse; the
  merge round needs the reading after the last Stop, and the hook is the session's own process.

## 5. Ruling

- **AD-037-R36. A milestone's earned value is the planned share of every Part whose `part_complete` record of the launch carries a token count no higher than the reading's; the reading is taken for every inspected launch once after its session exits and before its merge round; and no CPI reading opens a huddle.**
  The Parts recorded together therefore get one reading. The inspection after exit is `stations.inspect(...,
  exited=True)`, called at the return of `_run`'s wait, which both the serial pass and the worktree supervisor run
  before `finish_session`; it is idempotent by `answers`, waits for the stations lock (another inspector's single
  pass), writes no hard stop and reaps nothing (the session is gone), and a failure is a `station_error` row, never
  an exception out of `_run`. A milestone keeps every field (`cpi`, `earned`, `actual` among them) as a row for R8's
  chart. `dispatch.stations.cpi_huddle_below` is withdrawn: a `seldon.yaml` that still carries it is refused with
  this ruling's name. The launch's spend signal is SEL-158's `spend_estimate_passed` alone. Earlier `huddle` and
  `milestone` records are not closed or rewritten.

## 6. Amendment

- AD-037-R6 (c): "Earned value is the planned share of the completed Parts" now reads by R36 (Parts complete by the
  reading's token count); "CPI below 0.8 opens a huddle without stopping" is withdrawn by R36; the milestone is taken
  as R36 says.

## 7. Monitoring

The one number: the share of finished launches with a `part_complete` that have a `milestone`, read from the stores
by `docs/evidence/sel204/replay.py`: 5.2% on 2026-12-09 (76 of 1,463), predicted 100% of answerable launches. The
second: cpi huddles open with no cause, 6 on 2026-12-09, predicted to grow by 0. `replay.md` holds predicted beside
actual.

## 8. Not in this addendum

- The six open cpi huddles are not closed here; the RESULT gives each its `seldon dispatch huddle` line.
- factory's `scripts/lessons.py` reads `huddle` events by `opened_by`; it is factory's to change.
- Whether a job-level excursion of FC-15's chart should open a huddle is the operator's future design (SEL-158
  ADDENDUM 02 item 3).
