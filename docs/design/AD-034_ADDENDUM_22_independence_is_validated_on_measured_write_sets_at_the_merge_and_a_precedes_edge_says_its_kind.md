# AD-034 ADDENDUM 22: independence is validated at the merge on measured write sets, not predicted at launch; a kept branch holds what it wrote; append-only ledgers merge by union; and a precedes edge says its kind

**Date:** 2026-12-02. **Status:** Accepted. Decided by SEL-093
(`cc_tasks/2026-12-01_SEL-093_exclusivity_is_derived_from_measured_write_sets_and_a_precedes_edge_says_its_kind_the_design_from_factory_dn012.md`),
filed by factory FAC-155 from factory DN-012 section 7, items 1 and 2.
**Amends:** AD-034-R1 (SEL-004 decision 1). **Extends:** AD-034-R2 (the planner), R5 (the merge round), R7 (union
files); AD-029 section 1 (the `precedes` edge's properties); AD-037-R9 as amended by AD-037 ADDENDUM 10 (an opt-in
record with a measured baseline and a return rule). **Reads, does not amend:** AD-038-R40, R41 (the coordination
lane's enforced writes).
**Measured in:** `docs/evidence/sel093/write_sets.md` and its JSON rows, written at zero tokens by
`scripts/sel093_write_sets.py` (settings `scripts/sel093_write_sets.toml`) from the event stores and main reflogs of
seldon, factory, squiddy, hazbrief-mcp and critical-thinking-ai, window 2026-11-18T04:00Z to 2026-12-02T04:00Z.
**Code:** none. This addendum decides and plans; section 4 names the tasks that build it.

## 1. Evidence

Every number below is in the evidence file, section given in brackets.

1. **What the tasks wrote.** 590 finishes (551 merged, 39 merge-blocked) of 569 tasks, each write set read exactly:
   a merged branch's own commits from the fast-forward its merge round made, a blocked branch from its kept tree
   [1]. 11,762 non-union paths were written; 9,508 (81%) by one task only. 496 of the 590 launched exclusive; of the
   94 that declared `Exclusive: no`, 55 (59%) wrote outside their `Touches` [1].
2. **What the declarations held apart.** Of 1,888 pairs of tasks pending together with no `precedes` edge between
   them, the planner as declared held 1,821 (96%) apart, and 1,514 of those wrote no common path. 315 pairs (17%)
   wrote a common path [3].
3. **A common path is not a conflict.** For each common path, the two changes were compared on one line numbering
   (`git diff -U0` of the blobs at each fork and tip): 123 pairs would have conflicted, 78 would have merged clean,
   and 114 cannot be judged because a third writer changed the file between them [4]. 17 of the 123 conflict only
   on `.jsonl` ledgers that are not `merge=union`; 21 of those 23 files only ever had lines appended in the window
   [4]. With them merging by union, 106 of the 1,888 pairs (6%) would conflict, and at most 211 (11%) if every
   unknown pair did [4, the rule table].
4. **No prediction made before a task runs tells the conflicting pairs from the rest.** Each rule below holds a pair
   apart when the two tasks' proposals meet [4]:

   | rule | pairs held apart | conflicts it lets run together (known / unknown) |
   |---|---|---|
   | the planner as declared (`Exclusive`, `Touches`) | 96% | 2 / 2 |
   | `Touches` only (DN-012's option D) | 5% | 83 / 87 |
   | the files earlier tasks of the same kind wrote | 98% | 1 / 2 |
   | the repository's hot files (3 or more writers) that earlier tasks of its kind wrote | 96% | 6 / 3 |
   | named resources (files 2 or more pairs conflicted on), predicted by kind or by the task file's text, named from the first week and judged on the second | 7% | 91 / 85 |
   | none: every pair runs, the merge round decides | 0% | 106 / 105 |

   Every rule that lets fewer than ten conflicts through holds at least 96% of pairs apart. The others let through
   most of what running everything lets through. The holdout's first week holds only 44 pairs, so it names only
   seldon's and hazbrief-mcp's files: the conflicting files moved with the work (factory's and
   critical-thinking-ai's appeared in the second week), and that is the finding.
5. **Where conflicts sit** [4]: append-only ledgers (squiddy `kit/ledger/passes.jsonl` 16 pairs, factory
   `corpus/receipts.jsonl` 6, critical-thinking-ai `graphs/critical-thinking-evidence/cost_ledger.jsonl` 3);
   files a tool writes whole (factory `graphs/factory-kg/corpus/manifest.yaml` 8; critical-thinking-ai
   `graphs/critical-thinking-evidence/exports/EXPORT_VERSIONS.md` and `ledger/index.json`, 6 each; seldon
   `tests/fixtures/dispatch_serial_transcript.txt` 4; hazbrief-mcp's rendered `tevv.html` pages); and hand-edited
   registers (factory `docs/se/strs.md` 17, `decisions.md` 6).
6. **What actually blocked merges** [5]: 39 blocks, of which 18 were re-gate reds with no path named, 5 `ungated`
   and 5 rebase conflicts. Of the 5 rebase conflicts, two were Desktop commits to the same file on main (factory
   FAC-60's `bank/grants/2026-11-28.yaml`, FAC-76's `friction-log.md`). The other three changed nothing on main's
   reflog after the fork: FAC-140's own untracked logs, FAC-89 and SEL-045R. None was one dispatched task landing on
   another's files. Under the declared rules, 2 merges in 14 days rebased over another writer's change to a file they
   also wrote [5], so serial dispatch gives no measured rate of conflicts between concurrent tasks; item 3 is the
   estimate.
7. **Other writers of main** [6]: Desktop commits changed files tasks also wrote (factory `decisions.md` 11 times,
   `friction-log.md` 9, `bank/grants/2026-12-05.yaml` 34). A write-set rule that sees only dispatched tasks does not
   see them.
8. **The `precedes` edges** [7]: 323 filed in the window, 215 (67%) giving only "declared in the task file's
   **After:** header" as their reason. Of the 263 whose endpoints were both measured, 141 (54%) wrote a common path.
   No record says which of the others are reads-its-output and which are order only: reads are not recorded.

## 2. Prior art

### External

Held in factory's library graph and read in the parsed text under `~/kg-archive/factory-kg/built/parsed/`; each quote
was matched against its block. This task's Network line is `none`.

- **Build systems with dynamic dependencies: Mokhov, Mitchell and Peyton Jones 2018** (`mokhov2018buildsystems`).
  A restarting scheduler handles dependencies it cannot know in advance: "build tasks in an arbitrary initial order,
  discovering their dependencies on the fly; whenever a task calls fetch on an out-of-date key dep, abort the task
  ... eventually the previously aborted task is restarted" (p13 b163). "To reduce the number of aborts (often to
  zero) Excel records the discovered task order in its calc chain, and uses it as the starting point for the next
  build" (p13 b164). **Adopted** as the shape of R45: a task's write set is a dynamic dependency, discovered by
  running it, and the merge round is where a conflicting branch is stopped and later redriven. **Departed from** for
  the calc chain: Excel's cells recur from build to build, and seldon's tasks do not. The recurring units here are
  paths, and item 4's holdout shows a path-level history from one week did not carry to the next.
- **A conflict graph among pending changes: Ananthanarayanan et al. 2019** (`ananthanarayanan2019green`). SubmitQueue
  "constructs a conflict graph among pending changes" to "determine independent changes that can commit in
  parallel" (p4 b55). Its changes are already written when the analyzer reads them. On optimism: "abort rate
  increases as the probability of conflicting changes increase" (p3 b42), and its transactions "may need hours to
  finish. Therefore, the penalty of both optimistic and pessimistic execution is extremely high" (p13 b172).
  **Adopted**: conflicts are decided on changes already made (R45, R46), never on a guess. **Adopted as the limit**
  of R45: optimism pays only while conflicts are rare (item 3: 6% to 11%), and a failed validation here does not
  rerun the session. The kept branch is redriven to resolve only its conflict (factory DN-012 section 5: 50k to 80k
  tokens a repeat). That is why the opt-in carries a return rule.
- **Make: Feldman 1979** (`feldman1979make`): "it is very easy for a programmer to forget which files depend on which
  others" (p2 b10). **Adopted** as the cause of item 1's 59%, as DN-012 read it.

- library receipt: query "optimistic concurrency control validation restart transactions" | graph factory/factory-kg | release factory_kg_graph_20261201_fac157b_2026-12-01.json sha256:7539ae0eb0294770600532347367d01ad36ade80072844d0e6c45486e191b573 | rows ananthanarayanan2019green#b172:53906-55083, ananthanarayanan2019green#b203:61508-61730, ananthanarayanan2019green#b42:15208-16137, rec_claude_ai_export_0329a2b3622d#b35:2263-2355, rec_seldon_9481611a3090#b39:6869-7230, rec_claude_ai_export_e066b9f575d7#b119:48310-48568, rec_hazbrief_mcp_6dd554a76a99#b8:4144-4354, rec_squiddy_1d5af6922089#b22:5435-5691, rec_claude_ai_export_b22a55da248b#b286:69634-70315, rec_squiddy_b07f89b65278#b13:2457-2547, rec_squiddy_b07f89b65278#b14:2548-2964, rec_squiddy_b07f89b65278#b15:2965-3151, rec_ai_readiness_kg_8e7a7f1d0a42#b6:1658-1979, rec_squiddy_0e737c87f208#b36:4248-4363, rec_squiddy_0e737c87f208#b9:1383-1517, rec_squiddy_0e737c87f208#b16:1915-1981, rec_seldon_2388944ded0d#b181:34870-35220, rec_seldon_2388944ded0d#b120:24225-24365, rec_claude_ai_export_079bb429b5ef#b1752:374801-375145, rec_claude_ai_export_079bb429b5ef#b1059:233369-233503, rec_squiddy_61ef1c8eb636#b14:3988-4464, jacobson1988congavoid#b192:55781-55940, jacobson1988congavoid#b191:55613-55779, jacobson1988congavoid#b184:54463-54684, rec_squiddy_0b62f02c94ee#b2:882-1614, rec_claude_ai_export_acd1af6c4d30#b461:75212-75420, rec_seldon_2ced819301bf#b26:4081-4298, rec_seldon_b74a3ff44adc#b7:2526-2756, rec_claude_ai_export_b98a9aaf5135#b400:90904-91099, rec_arnold_2814553d9964#b9:1826-1982
- library receipt: query "restarting scheduler dynamic dependencies abort task discovered on the fly" | graph factory/factory-kg | release factory_kg_graph_20261201_fac157b_2026-12-01.json sha256:7539ae0eb0294770600532347367d01ad36ade80072844d0e6c45486e191b573 | rows mokhov2018buildsystems#b163:40963-41557, mokhov2018buildsystems#b164:41559-42004, mokhov2018buildsystems#b253:73695-73900, zaharia2012rdd#b103:31006-31723, zaharia2012rdd#b108:32716-33097, zaharia2012rdd#b38:11863-12427, rec_seldon_4bff6c99a6b5#b22:10502-10925, legunsen2016staticrts#b24:6707-7547, legunsen2016staticrts#b145:93189-93334, legunsen2016staticrts#b21:4795-5725, deerflow_readme#b896:345349-345962, deerflow_readme#b893:344814-345102, deerflow_readme#b886:342049-342390, dean2004mapreduce#b66:15471-15913, dean2004mapreduce#b61:14086-14514, dean2004mapreduce#b162:43754-44088, gligoric2015phd#b277:93063-93119, gligoric2015phd#b658:239793-239943, bell2015electrictest#b116:62924-63214, bell2015electrictest#b117:63216-64845, rec_claude_ai_export_31805e963e8f#b7:812-1655, rec_squiddy_ac6c4258d839#b706:169093-169481, rec_squiddy_ac6c4258d839#b511:108046-108676, rec_squiddy_ac6c4258d839#b218:49697-50090, nasa2011_system_safety_handbook_v1#b517:163244-163758, nasa2011_system_safety_handbook_v1#b492:153281-154186, nasa2011_system_safety_handbook_v1#b518:163760-164378, rec_claude_ai_export_50ac20f6c340#b353:108673-108928, rec_seldon_3b2b16e059c4#b2:713-1059, rec_ai_readiness_kg_c3da8ade27b9#b37:9958-10655, rec_claude_ai_export_e1001e2ac19f#b185:45061-45341, rec_claude_ai_export_6ded69bca0da#b400:76304-76808, rec_claude_ai_export_5340f4f4d017#b65:12918-13528, rec_claude_ai_export_572b7f321d81#b155:23813-23896, rec_claude_ai_export_572b7f321d81#b225:36453-36636, rec_claude_ai_export_572b7f321d81#b211:33142-33325, rec_seldon_f3e7e3a19341#b9:3187-3790, rec_seldon_f3e7e3a19341#b11:4214-4773, gastown_readme#b185:23783-24062
- library receipt: query "conflict graph among pending changes independent changes commit in parallel optimistic" | graph factory/factory-kg | release factory_kg_graph_20261201_fac157b_2026-12-01.json sha256:7539ae0eb0294770600532347367d01ad36ade80072844d0e6c45486e191b573 | rows ananthanarayanan2019green#b161:50308-50985, ananthanarayanan2019green#b22:6357-7234, ananthanarayanan2019green#b55:18895-19226, rec_claude_ai_export_b98a9aaf5135#b206:43064-43332, juloori2025ci#b48:15773-16395, juloori2025ci#b40:14098-14532, juloori2025ci#b12:4187-4820, caid2026#b7:2625-3426, caid2026#b210:101026-102124, rec_ai_readiness_kg_a3f67eb330c4#b9:2630-2925, rec_ai_readiness_kg_a3f67eb330c4#b19:4954-5025, rec_claude_ai_export_7a0169b0568a#b455:109634-109810, rec_claude_ai_export_f48c7b657a2b#b70:13717-13794, rec_claude_ai_export_50ac20f6c340#b174:55148-55462, rec_claude_ai_export_b2e7fa84e99a#b245:65557-66099, rec_claude_ai_export_b2e7fa84e99a#b238:63765-64158, rec_seldon_9481611a3090#b39:6869-7230, rec_icsp_notebook_484794f4da6d#b23:4674-4963, rec_seldon_66dbd1a6b223#b59:6495-6818, rec_claude_ai_export_25083c06718a#b423:116963-117635, rec_claude_ai_export_c05c3c7cf99c#b0:0-36, rec_icsp_notebook_d72b0edc1165#b6:1149-1419, rec_claude_ai_export_3fe4fa5778c3#b89:10978-11169, rec_claude_ai_export_40288489b997#b76:17286-17472, rec_claude_ai_export_05525330b24d#b15:4428-4558, rec_icsp_notebook_dea36dd8ee5c#b32:5678-5861, rec_icsp_notebook_dea36dd8ee5c#b14:2826-2895, rec_claude_ai_export_0b903e6bc7e9#b20:4304-4348
- library receipt: query "programmer forgets which files depend on which others make dependencies declared" | graph factory/factory-kg | release factory_kg_graph_20261201_fac157b_2026-12-01.json sha256:7539ae0eb0294770600532347367d01ad36ade80072844d0e6c45486e191b573 | rows rec_ai_readiness_kg_230cb58c1693#b6:1163-1258, rec_ai_readiness_kg_230cb58c1693#b24:5200-5443, memon2017googletesting#b37:14223-15162, memon2017googletesting#b126:38612-39054, zaharia2012rdd#b88:27184-27710, zaharia2012rdd#b107:32503-32714, mokhov2018buildsystems#b257:74240-74453, mokhov2018buildsystems#b171:44175-44760, mokhov2018buildsystems#b54:11577-11813, repo_kdense_claude_scientific_skills#b150:27814-28022, rec_claude_ai_export_9b2f629bd09b#b241:34228-34284, rec_claude_ai_export_9b2f629bd09b#b240:33930-34227, bogart2016breakapi#b110:51823-52650, bogart2016breakapi#b11:2909-3124, bogart2016breakapi#b154:69864-70043, gligoric2015phd#b306:105798-106476, gligoric2015phd#b400:152080-152503, gligoric2015phd#b315:110623-111481, feldman1979make#b119:18798-19111, feldman1979make#b5:752-1162, feldman1979make#b31:4866-5543, rec_claude_ai_export_292f6c2257e6#b466:62964-63123, rec_claude_ai_export_292f6c2257e6#b445:59852-59960, rec_arnold_acaafd1c78bd#b62:4948-5086, rec_claude_ai_export_97942a6f8b29#b257:41555-42001, rec_claude_ai_export_0c94389e0428#b563:64816-64875, rec_claude_ai_export_0c94389e0428#b1087:137879-137962, rec_claude_ai_export_97ead5e168da#b3362:298480-298826, rec_arnold_53f50072b2f9#b14:1655-1694, rec_claude_ai_export_a77ba566e26a#b113:37902-38373, rec_claude_ai_export_51fb43a02b60#b57:3942-3972, rec_claude_ai_export_c33464348eb3#b43:8187-8336, rec_claude_ai_export_c69185e04a0d#b173:27137-27300, bell2015electrictest#b63:30883-31409, bell2015electrictest#b89:46134-46811, bell2015electrictest#b140:76107-76187

**Not held, so named from memory and unverified.** Both library searches below returned nothing on point
(seldon-biblio: standards, requirements tooling and agent papers; library: arXiv lesson notes):

- Kung and Robinson 1981, optimistic concurrency control: read, validation and write phases, where a transaction that
  fails validation restarts. This is the canonical form of R45. They name starvation, a transaction that fails
  validation again and again, as its failure mode, which is CTAI-043's 0, 2 and 8 conflicts (DN-012 section 5) and
  the reason for R46.
- Bernstein 1966: two programs may run in parallel when neither's outputs meet the other's inputs and their outputs
  are disjoint. The compiler terms are flow, anti and output dependence. **Adopted** as R48's kinds: `reads` is a
  flow dependence and needs an order; `writes` is an output dependence, which for a line merge needs exclusion and
  no order.
- Brun, Holmes, Ernst and Notkin 2011 (Crystal) and Kasi and Sarma 2013 (Cassandra): merge conflicts between
  developers' workspaces are detected early by watching the writes as they happen, and Cassandra schedules tasks to
  avoid predicted conflicts. **Named**: Cassandra's prediction is the kind item 4 measured and found no better than
  the declarations here.
- Wang and Kimura 2016, mostly-optimistic concurrency control: optimistic in general, with pessimistic locks only on
  records whose measured abort rate is high. **Named** as what R49 would become if a repository's conflicting files
  stayed put from week to week. Item 4's holdout says they do not yet.

- library receipt: query "merge conflicts concurrent changes predicted before they happen scheduling tasks to avoid conflicts" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_omg_kerml_1#b6273:920256-920639, doc_omg_kerml_1#b6263:915753-916303, doc_omg_kerml_1#b6262:915513-915751, yu2026multiagentmemory#b49:7664-8528, yu2026multiagentmemory#b36:4119-4569, yu2026multiagentmemory#b48:7344-7662, ilyas2022saga#b199:75564-75720, ilyas2022saga#b87:29259-30046, ilyas2022saga#b73:23749-25322, doc_omg_sysml_v2_1#b948:372272-372383, doc_omg_sysml_v2_1#b934:369202-369441, doc_omg_sysml_v2_1#b879:354401-354620, doc_who_trs1033_annex4_1#b2423:662212-662453, doc_who_trs1033_annex4_1#b2427:662565-662659, doc_who_trs1033_annex4_1#b951:300635-300687, doc_nasa_swe_072_1#b980:179064-179123, doc_nasa_swe_072_1#b638:112334-112500, doc_nasa_swe_072_1#b513:89263-89333, doc_rfc9162_1#b207:34318-34487, doc_rfc9162_1#b506:88371-88406, doc_rfc9162_1#b84:16765-16937, lehman2020creativity#b227:104912-105124, lehman2020creativity#b139:72240-72436, lehman2020creativity#b305:117513-117705, arxiv_2104_03986#b220:80329-80662, arxiv_2104_03986#b205:75331-75664, arxiv_2104_03986#b215:78419-78746, nasa_oig_ig_12_012#b149:47963-48444, nasa_oig_ig_12_012#b231:78222-78756, nasa_oig_ig_12_012#b64:20482-20883, ilyas2023growing#b73:25582-26639, ilyas2023growing#b64:22478-22580, ilyas2023growing#b69:23386-24570, doc_sw_madr_1#b52:5959-5994, fuchss2025lissa#b181:72924-73257, fuchss2025lissa#b150:61672-62282, fuchss2025lissa#b32:8885-9306, doc_sw_openfasttrace_2#b23:4768-4807, li2024kgllm#b100:31369-31635, li2024kgllm#b38:10534-10943, li2024kgllm#b52:16175-16288, liu2024lostmiddle#b25:7622-7844, liu2024lostmiddle#b37:12104-12335, krakovna2020specgaming#b27:10454-10487, xiong2026alma#b215:87376-87415, xiong2026alma#b179:72281-72558, xiong2026alma#b362:114024-114148, amodei2016concrete#b126:75182-76015, amodei2016concrete#b47:23168-23687, amodei2016concrete#b25:11812-12749, liang2026skillnet#b353:132759-133164, liang2026skillnet#b361:137708-138611, liang2026skillnet#b349:130796-131155
- library receipt: query "merge conflicts concurrent changes predicted before they happen scheduling tasks to avoid conflicts" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-04-01_arXiv_2507_09089#p41:468:2253-2351, lesson:2026-04-01_arXiv_2507_09089#p4:33:998-1098, lesson:2026-04-01_arXiv_2507_09089#p6:46:0-49, lesson:2026-03-17_arXiv_2602_12670#p18:384:966-1354, lesson:2026-03-17_arXiv_2602_12670#p24:501:1870-2234, lesson:2026-02-12_arXiv_2602_08234#p15:364:1656-2316, lesson:2026-02-22_arXiv_2508_03341#p20:457:2300-2521, lesson:2026-02-22_arXiv_2508_03341#p11:238:3109-3315, lesson:2026-02-22_arXiv_2508_03341#p18:384:570-619, lesson:2026-02-21_arXiv_2506_15672#p37:946:600-690, lesson:2026-02-21_arXiv_2506_15672#p7:268:98-108, lesson:2026-02-21_arXiv_2506_15672#p36:927:2431-2453, lesson:2026-02-22_arXiv_2506_12508#p23:353:0-320, lesson:2026-02-22_arXiv_2506_12508#p26:371:0-911, lesson:2026-02-22_arXiv_2506_12508#p26:374:4262-4428, lesson:2026-02-22_arXiv_2509_09498#p6:168:3907-4312, lesson:2026-02-22_arXiv_2509_09498#p7:169:0-197, lesson:2026-02-22_arXiv_2509_09498#p7:170:199-217, lesson:2026-02-22_arXiv_2508_04903#p4:138:3483-3734, lesson:2026-02-22_arXiv_2508_04903#p4:147:4312-4702, lesson:2026-05-09_arXiv_2604_01707#p22:662:164-221, lesson:2026-05-09_arXiv_2604_01707#p5:163:243-262, lesson:2026-05-09_arXiv_2604_01707#p24:750:1018-1504, lesson:2026-02-21_arXiv_2602_07755#p63:1300:2378-2470, lesson:2026-02-21_arXiv_2602_07755#p63:1290:1420-1666, lesson:2026-02-21_arXiv_2602_07755#p70:1457:655-919, lesson:2026-02-22_arXiv_2404_10775#p9:208:1445-3125, lesson:2026-02-22_arXiv_2404_10775#p9:201:306-440, lesson:2026-02-22_arXiv_2404_10775#p7:166:3353-4035, lesson:2026-03-17_arXiv_2601_21557#p26:469:2053-2169, lesson:2026-03-17_arXiv_2601_21557#p23:409:2033-2301, lesson:2026-07-15_arXiv_2003_02320#p52:812:3999-4387, lesson:2026-02-22_arXiv_2405_14314#p33:1026:544-1299, lesson:2026-02-22_arXiv_2405_14314#p34:1028:7-1184, lesson:2026-02-22_arXiv_2405_14314#p31:1005:2002-2184, lesson:2026-02-22_arXiv_2502_18836#p2:28:2744-2946, lesson:2026-02-22_arXiv_2502_18836#p12:322:1594-2867, lesson:2026-02-22_arXiv_2502_18836#p2:21:20-738, lesson:2026-03-22_arXiv_2512_12818#p15:269:2125-2312, lesson:2026-04-12_arXiv_2403_05530#p149:2145:3194-3210, lesson:2026-04-12_arXiv_2403_05530#p27:440:2221-3821, lesson:2026-02-21_arXiv_2404_13501#p10:161:0-324, lesson:2026-02-21_arXiv_2404_13501#p27:387:3639-4873, lesson:2026-02-22_arXiv_2501_13072#p16:408:1280-1331, lesson:2026-03-29_arXiv_2411_15594#p59:770:3838-4310, lesson:2026-03-29_arXiv_2411_15594#p29:420:917-931
- library receipt: query "data dependence input output sets two tasks run in parallel Bernstein conditions" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows ilyas2022saga#b195:74695-74911, ilyas2022saga#b81:27041-27225, ilyas2022saga#b75:25366-25950, liang2026skillnet#b126:52668-53047, liang2026skillnet#b147:63980-65120, liang2026skillnet#b119:45983-47223, doc_omg_sysml_v2_1#b881:354658-355409, doc_omg_sysml_v2_1#b2466:662450-662674, doc_omg_sysml_v2_1#b935:369443-369664, doc_who_trs1033_annex4_1#b1275:354972-355092, doc_who_trs1033_annex4_1#b1369:379137-379359, doc_who_trs1033_annex4_1#b1318:365037-365285, zhang2026rlm#b30:11130-11454, zhang2026rlm#b31:11456-11642, zhang2026rlm#b246:124757-125065, doc_rfc9162_1#b344:62256-62665, doc_rfc9162_1#b55:13317-13565, doc_rfc9162_1#b130:22971-23072, zhuge2024agentjudge#b65:14260-14620, zhuge2024agentjudge#b321:87687-87714, zhuge2024agentjudge#b286:74826-75407, doc_sw_cog_1#b37:5016-5099, doc_sw_sphinx_needs_2#b243:14648-14658, ilyas2023growing#b12:2304-2656, ilyas2023growing#b74:26641-27410, ilyas2023growing#b73:25582-26639, li2024kgllm#b46:15079-15648, li2024kgllm#b55:16655-17072, li2024kgllm#b29:8284-8560, xiong2026alma#b293:100557-100628, xiong2026alma#b31:19906-20601, xiong2026alma#b403:126479-127029, zhao2024expel#b42:19286-19658, zhao2024expel#b189:61184-61793, zhao2024expel#b128:47478-47688, li2024selfroute#b79:26727-27166, li2024selfroute#b67:22709-23834, li2024selfroute#b72:24579-25038, doc_omg_kerml_1#b866:295974-296218, doc_omg_kerml_1#b469:201896-202033, doc_omg_kerml_1#b1823:446487-446640, doc_sw_requiem_1#b49:3334-3439, arxiv_2104_03986#b148:57321-57622, arxiv_2104_03986#b220:80329-80662, arxiv_2104_03986#b47:19143-19572, amodei2016concrete#b115:64926-65666, amodei2016concrete#b249:102068-102407, amodei2016concrete#b250:102409-102634, doc_nasa_swe_072_1#b375:60006-60182, doc_nasa_swe_072_1#b364:57686-58363, doc_nasa_swe_072_1#b587:99298-99345, liu2024lostmiddle#b45:13603-13840, liu2024lostmiddle#b19:3584-4290, liu2024lostmiddle#b72:22359-22841
- library receipt: query "data dependence input output sets two tasks run in parallel Bernstein conditions" | graph library | release library_graph_20261110_sq133r_b.r1_2026-11-13.json sha256:c38db2b4106bbc762c984d545e044a60ac0a91923254ba2e4de8cf8a3964d784 | rows lesson:2026-02-22_arXiv_2505_14996#p18:383:2185-2382, lesson:2026-02-22_arXiv_2505_14996#p18:382:2060-2183, lesson:2026-02-22_arXiv_2505_02484#p169:2202:370-532, lesson:2026-02-22_arXiv_2505_02484#p189:2545:847-1007, lesson:2026-02-22_arXiv_2505_02484#p145:1766:1474-1630, lesson:2026-04-12_arXiv_2407_08608#p6:119:872-1099, lesson:2026-02-22_arXiv_2412_05255#p11:292:2225-2655, lesson:2026-02-22_arXiv_2412_05255#p11:294:3285-3605, lesson:2026-02-22_arXiv_2412_05255#p11:293:2657-3283, lesson:2026-02-22_arXiv_2303_16434#p9:149:2037-2134, lesson:2026-02-22_arXiv_2506_04178#p24:357:0-380, lesson:2026-02-22_arXiv_2506_04178#p25:383:1060-1263, lesson:2026-02-22_arXiv_2506_04178#p23:343:0-310, lesson:2026-02-21_arXiv_2509_25140#p23:439:3870-4476, lesson:2026-02-22_arXiv_2410_18963#p4:66:286-305, lesson:2026-02-22_arXiv_2408_06292#p141:2010:105-217, lesson:2026-02-22_arXiv_2408_06292#p61:853:654-1338, lesson:2026-02-22_arXiv_2408_06292#p8:53:954-1638, lesson:2026-04-13_arXiv_2310_11324#p7:206:190-491, lesson:2026-04-13_arXiv_2310_11324#p21:588:620-1301, lesson:2026-04-13_arXiv_2310_11324#p26:777:1854-2233, lesson:2026-03-13_arXiv_2204_07309#p13:444:5515-5733, lesson:2026-03-13_arXiv_2204_07309#p5:149:5619-6878, lesson:2026-02-22_arXiv_2205_10625#p38:534:1147-1503, lesson:2026-02-22_arXiv_2205_10625#p43:631:791-1143, lesson:2026-02-22_arXiv_2205_10625#p43:636:1903-2266, lesson:2026-04-12_arXiv_1911_02150#p3:44:2237-2883, lesson:2026-04-12_arXiv_1911_02150#p4:45:0-601, lesson:2026-04-12_arXiv_1911_02150#p2:22:871-1630, lesson:2026-02-13_arXiv_2512_24601#p38:514:1114-1916, lesson:2026-04-16_10_18653_v1_2025_acl_long_371#p8:353:818-1416, lesson:2026-02-22_arXiv_2503_01935#p28:510:2165-2412, lesson:2026-02-22_arXiv_2503_01935#p19:369:167-247, lesson:2026-05-09_arXiv_2602_22302#p19:328:0-303, lesson:2026-05-09_arXiv_2602_22302#p18:327:2893-3179, lesson:2026-05-09_arXiv_2602_22302#p20:354:0-804, lesson:2026-02-27_arXiv_2510_26493#p16:230:1795-2616, lesson:2026-02-22_arXiv_2505_03209#p6:160:1544-1743, lesson:2026-03-15_10_1103_physrevresearch_3_023255#p4:93:2882-3624, lesson:2026-03-15_10_1103_physrevresearch_3_023255#p7:291:2036-2634, lesson:2026-03-15_10_1103_physrevresearch_3_023255#p10:350:3827-4765

### Internal

- SEL-004 decision 1 and AD-034-R1 ("Independence is declared per task, by resource, and the scheduler never
  infers it", the comment above `HEADER_EXCLUSIVE` in `seldon/core/dispatch.py`). **Amended** (section 3): the part
  that held, no inference from a prediction, is kept and now measured. The part that set the default, that only a
  declaration frees a task, is opened to a project that opts in to validation at the merge.
- **AD-029** (finish-to-start `precedes`, with the other PDM link types rejected because nothing scheduled durations)
  is **extended** by a kind that is not a PDM link type. It says why the order exists, and only `writes` changes what
  the planner does.
- AD-037-R9 as amended by AD-037 ADDENDUM 10 (an opt-in names its measured baseline; the merge-blocked share
  decides a return). **Adopted** unchanged as the form of R45's opt-in.
- AD-038-R40, R41 (a lane task's declared writes, enforced at the merge). **Kept**: a declaration the merge
  enforces stays the way to run beside an exclusive build.
- **ai-readiness-kg DN-013-R3** ("the precedes graph already says which tasks are independent") and AD-034's answer
  ("It does not"). **Kept**: item 8's 54% says an edge does not say whether its tasks write alike.
- **factory DN-012 section 7, items 1 and 2.** Item 2 (a kind per edge) is **adopted** as R48. Item 1 is **adopted in
  part**: the measured write set and the kept branch's hold become R45 and R46. Its proposal step ("proposes
  `Touches` at registration from the task's own paths and the repository's shared resources") is **declined** on item
  4. Its option D (32% less replayed waiting) is an upper bound that lets 83 known conflicts through.

- internal receipt: query "Exclusive Touches declared never inferred write set" | repo seldon@143c1e78a635d02ca6116ca14f94ec39241bab02 | hits docs/decisions/REGISTER.md:9
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo squiddy@b98678da094b41a62fe85ccccd5b13d4dc2f414b | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo ai-readiness-kg@e4ddbd649bff839cd3e9213d2d30ca2366119075 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo arnold@fc20c7de9824d9f7d6b6a0455343601415ae3115 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo icsp_notebook@d0713525374767e62247ba6dd1f158b738cdf082 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo hazbrief-mcp@61e7d44e630efa574cc5b413af0f5edfc9b51418 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo critical-thinking-ai@226937b93c79896d5037f5a451658de198b8fd32 | hits none
- internal receipt: query "Exclusive Touches declared never inferred write set" | repo factory@1324c5f4272d5ab05c8f5d8cc2273235a2f69ee9 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo seldon@143c1e78a635d02ca6116ca14f94ec39241bab02 | hits docs/decisions/REGISTER.md:9
- internal receipt: query "precedes edge kind same paths reads output order" | repo squiddy@b98678da094b41a62fe85ccccd5b13d4dc2f414b | hits docs/decisions/REGISTER.md:9
- internal receipt: query "precedes edge kind same paths reads output order" | repo ai-readiness-kg@e4ddbd649bff839cd3e9213d2d30ca2366119075 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo arnold@fc20c7de9824d9f7d6b6a0455343601415ae3115 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo icsp_notebook@d0713525374767e62247ba6dd1f158b738cdf082 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo hazbrief-mcp@61e7d44e630efa574cc5b413af0f5edfc9b51418 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo aacps-ai-policy@42d2afe15866ef77380603f3209f2ee9e4454be4 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo critical-thinking-ai@226937b93c79896d5037f5a451658de198b8fd32 | hits none
- internal receipt: query "precedes edge kind same paths reads output order" | repo factory@1324c5f4272d5ab05c8f5d8cc2273235a2f69ee9 | hits docs/decisions/REGISTER.md:9

## 3. Rulings

- **Amends AD-034-R1: Independence is declared per task, by resource; in a project whose accepted record under AD-034-R45 sets `dispatch.concurrency: optimistic`, two tasks that declare nothing are instead validated at the merge round on their measured write sets; in neither case does the scheduler infer independence from a prediction of what a task will write.**
  Item 4: every prediction measured either holds as many pairs apart as the declarations or lets most conflicts
  through.
- **AD-034-R45. A project may set `dispatch.concurrency: optimistic` only while an accepted record anchored at AD-034-R45 names it, that record stating the project's baseline as AD-037-R9's opt-in record does and that the project's append-only ledgers merge by union (AD-034-R47); under it a task with no `Exclusive` header is not exclusive and declares no write set, a declared `Exclusive: yes` still runs alone, a declared `Touches` still defers an overlapping declared candidate, and two tasks that declare nothing are never held apart at launch but decided by the merge round on their measured write sets (rebase, re-gate on overlap, union check); after 7 days the project records the same reading and returns to `declared` if its share of finishes blocked `rebase_conflict`, or `regate_red` on overlapping files, is above the baseline's.**
  `declared` stays the default and is today's behaviour. The basis is item 3 (6% to 11% of co-pending pairs would
  conflict once ledgers merge by union) against item 2 (96% held apart, 80% of them needlessly). The return rule
  compares a share with a share, as R9's does, and has no other measured basis. A project opts in to two slots
  (AD-037-R9) and to optimism (R45) by separate records, so each one's effect is read on its own.
- **AD-034-R46. Under `dispatch.concurrency: optimistic` a kept branch (a task blocked with its worktree kept for a redrive) holds its measured write set, the non-union paths it changed since its fork, until it lands or is ended: another task's merge round whose measured writes meet a held path waits and is retried each round for at most `dispatch.kept_hold_s`, after which it proceeds and the lapse is recorded with the paths, and the holding task's redrive goes first among launches.**
  Both sides are measured, so the hold costs no prediction. Kung and Robinson's starvation and CTAI-043's growing
  conflicts are the case it closes. Under `declared` it is not built: item 6 found no block in 14 days that one task
  caused by landing on a kept branch's files. `kept_hold_s` has no measured basis; the building task records every
  hold and every lapse so the first week measures it.
- **AD-034-R47. A JSON-lines file that every writer only appends to is named `merge=union` in its repository's `.gitattributes`, where AD-034-R7's check reads every line the merge adds; a file main's history rewrites is not.**
  Item 3: 17 of the 123 conflicting pairs conflict only on such ledgers. The measured list is in the evidence's
  ledger table: 21 append-only files (squiddy `kit/ledger/passes.jsonl`; factory `corpus/receipts.jsonl`;
  critical-thinking-ai `graphs/critical-thinking-evidence/cost_ledger.jsonl` and `catalog_basis.jsonl`; each
  repository's `docs/reviews/*/issues.jsonl`). factory's `graphs/factory-kg/ledger/open.jsonl` (rewritten: 6,494 lines
  added, 6,495 deleted) and `graphs/factory-kg/catalog_basis.jsonl` (4 deleted) are not union. Each repository
  writes its own attributes.
- **AD-034-R48. A `precedes` edge carries `kind`: `reads` (the successor reads what the predecessor writes; finish-to-start, as AD-029), `writes` (both write the same paths and neither needs the other's result: the planner never runs them at once, either may go first, and the successor's c2 does not wait for the predecessor's completion), or `order` (an order with no data reason; finish-to-start); an edge with no kind is `order`; the After header names it as `<task> (reads|writes|order)`; and the successor's merge records whether the two tasks' measured write sets met.**
  Item 8 is the reason (67% of edges say only that the header declared them) and the audit's baseline (54% of
  measured edges had endpoints that wrote alike). A `writes` edge is Bernstein's output dependence: it needs
  exclusion, not order.
- **AD-034-R49. No repository declares a `dispatch.resources` entry on this measurement: a resource binds only a task that names it, and naming them by a task's kind or text either held every pair apart (in-sample) or let 91 of 93 conflicts through (holdout); the conflicting files are ledgers (R47), files a tool writes whole, and hand-edited registers, and what to do with a tool-written file (regenerate it after the merge, or stop tracking it) is its repository's decision.**
  Mokhov et al.'s early cutoff and Feldman's generated outputs are the prior art for treating a tool-written file as
  an output, not a source. A rerun of `scripts/sel093_write_sets.py` with a later window is what would show a
  repository's conflicting files staying put, and that is when Wang and Kimura's hot-record locks would apply.

## 4. The tasks this plans (none is filed here)

1. **seldon: a `precedes` edge says its kind** (R48). `kind` on the `precedes` relationship in
   `seldon/domain/research.yaml` (a minor version bump; `tests/test_domain.py` pins it). The After grammar
   `<task> (reads|writes|order)` in `cc register` and in `seldon task precede --kind`. c2 skips `writes` edges, and
   the planner holds a `writes` pair apart. The merge records `edge_writes_met` for each edge of the merged task.
   Tests: a `writes` pair never runs at once, either launches first, and an unkinded edge behaves exactly as today.
2. **seldon: optimistic validation and the kept branch's hold** (amended R1, R45, R46). `dispatch.concurrency:
   declared|optimistic`, refused at load as `optimistic` unless an accepted R45 record names the project.
   c10/`plan_launches` under optimistic (an absent `Exclusive` header is not exclusive). The hold in `_merge`, with
   `dispatch.kept_hold_s`, `kept_hold_waited` and `kept_hold_lapsed` records, and the redrive first. `seldon
   dispatch status` prints the R45 reading. A planted control for each limit (AD-038-R45): two undeclared tasks
   launch together; a merge meeting a held path waits; the serial transcript at `declared` is unchanged.
3. **Each consumer's own task, filed by its coordinator:** R47's `.gitattributes` lines (squiddy, factory,
   critical-thinking-ai), and R49's disposition of its tool-written files (factory and critical-thinking-ai graph
   indexes and manifests, hazbrief-mcp's rendered pages, seldon's serial transcript fixture).
4. **The first reading:** after a project's first week under R45, rerun `scripts/sel093_write_sets.py` with that week
   as its window, so the hunk estimate of item 3 is checked against real concurrent merges.

## 5. What this does not change

- No project's `max_parallel`, no `Exclusive` default under `declared`, and `plan_launches` as built: this addendum
  decides and plans.
- AD-034 section 6 stands: a task whose files main did not touch is not re-gated, and a semantic conflict with no
  common path (DN-012's CTAI-033, a Work retired on main) is outside any file rule.
- Desktop commits to main are not held by R46 (item 7). They are the operator's, and the dispatcher sees them only as
  main moving.
- The coordination lane (AD-038-R40, R41) keeps its declared, enforced writes.
