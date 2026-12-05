# AD-031 ADDENDUM 02: recall hands the previous task of the series first

**Date:** 2026-12-05. **Status:** Accepted. Implemented by SEL-061
(`cc_tasks/2026-11-27_SEL-061_recalls_use_recounted_a_week_after_sel_060s_selection_reached_main.md`).
**Extends:** AD-031-R5 (the touch selection's order, ADDENDUM 01), which this amends; R7 (replay before adoption),
which this follows. One new ruling, AD-031-R8.
**Code:** `seldon/core/recall.py` (`selection_of`, `_touch_hits` stage 0, `_code_parts`); `seldon.yaml`
`recall.selection.max_previous_hits`.
**Tests:** `tests/test_sel061_previous_task_stage.py`.
**Evidence:** `docs/evidence/sel061/part_a.md` (with `part_a_tables.md`), `docs/evidence/sel061/part_b.md` (with
`replay_rows.jsonl`, `replay_rows_after_cited.jsonl`).

## 1. Evidence

1. **SEL-060's replay saw the gap.** In 8 of factory's last 30 tasks, the one hit the old list held and the new list
   lost was the RESULT of the previous task of the same kind (OODA-011 for OODA-012). The session opened it, and the
   task file did not cite it (`docs/evidence/sel060/replay.md` section 2).
2. **The week's sessions read it unprompted.** Under the touch selection, 637 sessions had an earlier task of their
   code prefix with a RESULT on main before they launched, and recall did not hand them that RESULT. 131 of them
   (20.6%, Wilson 95% 17.6 to 23.9%) opened it anyway: OODA 15.6%, FAC 10.9%, SEL 31.0%, CTAI 28.9%. Handed hits
   were opened less often: cited ones 17.8% (n 3,810) and file-history ones 5.0% (n 398) (SEL-061 Part A).
3. **Replayed both ways (R7)** on the last 30 tasks of seldon, factory and critical-thinking-ai. Sessions opened 31,
   22 and 28 of their recorded lists' hits. With the stage after the cited stage the counts were 44, 25 and 36; with
   it first they were 47, 27 and 36. After the cited stage, factory's OODA lists, full of citations, left it 3 slots in
   30 tasks.

## 2. Prior art

### External

- **The last item in a sequence predicts the next one best.** Next-item recommendation models a user's sequence as a
  Markov chain whose strongest signal is the immediately preceding item (Rendle, Freudenthaler and Schmidt-Thieme
  2010, "Factorizing personalized Markov chains for next-basket recommendation", WWW). Named, not fetched; the
  library search below found nothing on point. Adopted: the series' latest RESULT is the predecessor, and only that one.
- **Recency as locality.** Denning's working set (1968, "The working set model for program behavior", CACM): what was
  referenced most recently is what will be referenced next. Named. Adopted for "only the latest": the stage does not
  reach further back to fill its slot.
- **A developer's task context.** Mylyn (Kersten and Murphy 2006, "Using task context to improve programmer
  productivity", FSE) gives a task the artifacts its earlier, related work touched. Named. Hipikat and ROSE, already
  adopted in ADDENDUM 01 for the file stage, rank by shared artifacts. This stage ranks by place in a series.
- The library arm:
  - library receipt: query "the most recent item in a user's sequence predicts the next one" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_sw_openfasttrace_ug_reference_console_tracing_report#b15:1522-1622, doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b19:3163-3488, liu2024lostmiddle#b103:37207-37829, liu2024lostmiddle#b146:45985-46103, liu2024lostmiddle#b90:30429-31273, browning2014doorstop#b56:14852-15147, browning2014doorstop#b41:9916-10378, browning2014doorstop#b77:17931-18372, doc_omg_kerml_1#b6297:924759-924793, doc_omg_kerml_1#b5017:791333-791652, doc_omg_kerml_1#b4897:785156-785380, doc_premis_3_0_1#b856:386177-386556, amodei2016concrete#b278:106943-107141, amodei2016concrete#b231:99197-99353, amodei2016concrete#b301:110564-110728, xiong2026alma#b222:88059-88138, xiong2026alma#b43:24551-24817, xiong2026alma#b21:15047-15398, doc_omg_sysml_v2_1#b7418:1076990-1077062, doc_omg_sysml_v2_1#b669:299995-300251, doc_omg_sysml_v2_1#b8540:1125057-1125209, li2024kgllm#b38:10534-10943, li2024kgllm#b123:35745-36055, li2024kgllm#b27:7457-7980, nygard2011adr#b65:7432-7438, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b26:6374-6589, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b17:3451-4242, doc_sw_openfasttrace_ug_use_cases_understanding_and_fixing_broken_requirement_branches#b25:5767-6372, zhang2026rlm#b211:112956-113538, zhang2026rlm#b152:69622-70172, zhang2026rlm#b229:118742-119430, arxiv_2104_03986#b222:80931-81334, arxiv_2104_03986#b179:67491-67832, arxiv_2104_03986#b217:79148-79635, ilyas2022saga#b229:81924-82081, ilyas2022saga#b152:61235-62135, ilyas2022saga#b94:32003-32788, doc_sw_openfasttrace_ug_reference_report_summary#b7:592-781, doc_w3c_prov_o_1#b2523:180428-180650, li2024selfroute#b45:15606-15998, li2024selfroute#b46:16000-16332, li2024selfroute#b116:35908-36097, chen2023chatgpt#b102:40272-40726, chen2023chatgpt#b124:50146-50403, arxiv_2406_14325#b151:72677-72918, arxiv_2406_14325#b231:90336-90470
  - library receipt: query "the most recent item in a user's sequence predicts the next one" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-02-22_arXiv_2503_11586#p18:406:2074-2165, lesson:2026-02-21_arXiv_2510_08558#p5:178:3283-3360, lesson:2026-02-21_arXiv_2510_08558#p5:123:0-348, lesson:2026-02-22_arXiv_2507_23773#p5:157:4361-4514, lesson:2026-02-22_arXiv_2507_23773#p24:570:768-1433, lesson:2026-02-22_arXiv_2507_23773#p30:637:345-517, lesson:2026-02-22_arXiv_2511_09127#p12:363:1974-2338, lesson:2026-02-22_arXiv_2511_09127#p15:405:23-340, lesson:2026-02-22_arXiv_2511_09127#p18:569:3016-4011, lesson:2026-02-22_arXiv_2503_10265#p7:134:1285-1314, lesson:2026-02-22_arXiv_2503_10265#p4:86:1327-1589, lesson:2026-02-22_arXiv_2410_03450#p26:497:1246-1356, lesson:2026-02-22_arXiv_2410_03450#p16:333:2476-2653, lesson:2026-02-22_arXiv_2310_20025#p6:93:2055-2113, lesson:2026-02-22_arXiv_2310_20025#p5:85:2784-2832, lesson:2026-02-22_arXiv_2407_14414#p11:267:1755-1912, lesson:2026-02-22_arXiv_2410_13232#p15:303:1751-2080, lesson:2026-02-22_arXiv_2410_13232#p30:557:1636-2011, lesson:2026-02-22_arXiv_2410_13232#p28:528:2436-3123, lesson:2026-02-22_arXiv_2506_01391#p18:305:1146-1299, lesson:2026-02-22_arXiv_2501_15355#p20:321:532-695, lesson:2026-03-17_arXiv_2602_02474#p28:568:363-677, lesson:2026-02-12_arXiv_2602_08234#p17:395:2459-2564, lesson:2026-02-22_arXiv_2410_14157#p14:311:3119-3233, lesson:2026-02-22_arXiv_2410_14157#p12:287:2563-3017, lesson:2026-02-22_arXiv_2506_08007#p3:35:1107-1372, lesson:2026-02-22_arXiv_2506_08007#p13:228:28-353, lesson:2026-02-22_arXiv_2506_08007#p14:248:756-1146, lesson:2026-02-22_arXiv_2309_08172#p12:120:1321-1960, lesson:2026-02-22_arXiv_2309_08172#p10:92:2354-2504, lesson:2026-02-22_arXiv_2309_08172#p11:108:1365-1416, lesson:2026-06-16_arXiv_2509_04664#p17:261:1667-1872, lesson:2026-02-22_arXiv_2407_07086#p34:437:73-1742, lesson:2026-02-22_arXiv_2407_07086#p33:418:378-651, lesson:2026-02-22_arXiv_2407_07086#p26:335:2348-3387, lesson:2026-02-22_arXiv_2508_08997#p17:229:391-662, lesson:2026-02-22_arXiv_2404_03683#p10:243:858-977

### Internal

- internal receipt: query "previous check-in RESULT" | repo seldon@252a2363fb1dd9e15f33ac36f7d67cefb59d6c5a | hits none
- internal receipt: query "previous check-in RESULT" | repo squiddy@1d827b5795079f84d41f119875ba2ca6c797b875 | hits none
- internal receipt: query "previous check-in RESULT" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "previous check-in RESULT" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits none
- internal receipt: query "previous check-in RESULT" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "previous check-in RESULT" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "previous check-in RESULT" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "previous check-in RESULT" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "previous check-in RESULT" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "previous check-in RESULT" | repo critical-thinking-ai@29277e2876b6e20522a17e6e06296842cf722381 | hits none
- internal receipt: query "previous check-in RESULT" | repo factory@e36d0c1603c66b326ca214092eb4ee2aa7780b00 | hits docs/se/strs.md:204, docs/decisions/REGISTER.md:9
- internal receipt: query "previous task of the same series" | repo seldon@252a2363fb1dd9e15f33ac36f7d67cefb59d6c5a | hits none
- internal receipt: query "previous task of the same series" | repo squiddy@1d827b5795079f84d41f119875ba2ca6c797b875 | hits none
- internal receipt: query "previous task of the same series" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "previous task of the same series" | repo arnold@aabf0f2bda63ab82193b6e791e55e1f86626c1fc | hits docs/decisions/REGISTER.md:10
- internal receipt: query "previous task of the same series" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "previous task of the same series" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "previous task of the same series" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "previous task of the same series" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "previous task of the same series" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "previous task of the same series" | repo critical-thinking-ai@29277e2876b6e20522a17e6e06296842cf722381 | hits none
- internal receipt: query "previous task of the same series" | repo factory@777610e4271026ac6c98c0a6e9b5cc064f6d8f00 | hits none

What the record held: SEL-060's replay (the observation this answers) and ADDENDUM 01's stage 4, which already
groups tasks by code prefix for dead ends. Nothing else is on point. arnold's register line matched on generic words.
factory's `docs/se/strs.md` lines 204 to 217 are stakeholder needs about echoing check-ins (FAC-StRS-094), which is
not retrieval.

## 3. Rulings

- **AD-031-R8. With `recall.selection.mode: touch` and `max_previous_hits` above 0, registration hands first the RESULT of the latest earlier task in the repository with the same code prefix and a lower number (at most `max_previous_hits`, the latest first), with the why line `<code> is the latest earlier <prefix> task with a RESULT`, or `the task cites <code>` when the task cites it; R5's stages follow. Absent or 0, the stage is off and R5's list is unchanged.**
  The number is the code's digits, so a letter suffix (`SEL-045R`) is a re-filing at the same number and not its own
  predecessor. Only the registering repository's RESULTs count. `as_of` (a replay) picks the predecessor the record
  held that day. seldon.yaml sets 1.

R5 is amended, not superseded: its stages and their order stand after R8's.

## 4. What this does not change

- `max_file_hits` stays at 1. SEL-061 B.1: opened 5.0% (Wilson 3.3 to 7.6%), above SEL-060's 2.2% bar for removing it.
- The lexical selection (`mode: lexical`, or no `selection:` block) and the repositories still on copied blocks
  (squiddy, ai-readiness-kg, arnold).
- The hit line and its why line, and the `recall_listed` and `recall_used` records. The new stage's arm is named
  `previous`.
