# AD-037 ADDENDUM 16: a consumer pinned to a release is not held by its producer's release step, and no consumer by the reach table's recording

**Date:** 2026-12-10. **Status:** Accepted. Decided in the task that builds it, SEL-218
(`cc_tasks/2026-12-10_SEL-218_filing_d59d94e1_is_answered_a_consumer_s_pass_is_held_on_its_producer.md`, filed by
seldon DIAG-007), which answers factory's filing d59d94e1
(`cc_tasks/2026-12-09_filing_from_factory_factorys_pass_is_refused_whole_for_seldons_pass_because_the_two_dispatchers_fire_in_phase.md`).
Its step 4 says "either R17 stands with the re-record's phase named, or R17 is amended to say which stretches of the
pass phase hold a pinned consumer". The operator may override it afterwards.
**Amends:** AD-037-R17 (ADDENDUM 05), twice: Amendment 16.1 names the re-record's phase; Amendment 16.2 names the
one stretch of the pass phase that does not hold a pinned consumer.
**Reads, does not amend:** AD-037-R18 (the pins), R20 (a running gate's progress), R26 to R30 (ADDENDUM 11, a process
runs one release), R33 to R35 (ADDENDUM 14, a consumer moves to a release at stated times after its own gate);
AD-034-R38 as amended by ADDENDUM 35 (when the scheduled run comes due, unchanged); SEL-004 decision 6 (a pass never
waits on a held lease, unchanged).
**Code:** `seldon/core/stations.py` (`PINNED_PASS_STRETCHES`, `_pinned`, `_holds(..., pinned)`,
`environment_premise(..., pinned=)`, `_lease_view`'s `stretch`); `seldon/core/dispatch.py` (`STRETCH_RELEASE`,
`PASS_STRETCHES`, `mark_stretch`, `in_stretch`; `mark_phase` ends a stretch); `seldon/commands/dispatch.py`
(`_promote_release` runs in the stretch); `seldon/commands/dispatch_gate.py` (`record_reach(..., phase=)`,
`CALL_SITE_REACH_RECORD`, `run_scheduled`).
**Tests:** `tests/test_a_reach_re_record_does_not_hold_a_consumer.py`, `tests/test_sel043_environment_window.py`.
**Evidence:** `docs/evidence/pass_phase_holds/` (`reads_and_writes.md`, `replay.md`, `holds_split_2026-12-09.md`,
`replay_2026-12-09.txt`, `replay_2026-12-10.txt`, `tools/`).

## 1. Observed

- factory, 2026-12-09: 16 of its 64 passes were refused whole naming seldon in phase `pass` with no task (DIAG-007
  `refusals.md`). 2026-12-10 to 08:13Z: 8 more of 35.
- seldon's pass lease, 2026-12-09: 115 holds, 29,732 s, median 68 s, 17 over 300 s. Since seldon's second lane
  (2026-12-08) sessions run under supervisors, so the lease is held for passes and merges, the two phases that hold.
- Replayed (`replay.md` section 2): 5 of the 16 refused passes fell in seldon's release step (build, smoke,
  promote), whose holds ran 440, 932 and 1,545 s; 11 fell in the pass's other work. 2026-12-10: 3 of 8 in the release
  step. The release step was 2,559 s of the 29,732 s held (a lower bound, measured to its last record).
- Not yet seen, certain from the code: the scheduled run's reach re-record ran its recording after the gate's `gate`
  mark was put back, so the lease read `pass` for all of it (2,702.6 s by hand on 2026-12-09, about eight of
  factory's fires).

## 2. Cause

R17 (2026-11-24) holds a consumer for the whole `pass` phase because the pass writes the producer's primary checkout,
"which is what every consumer imports". Since SEL-114 a `seldon` process runs one immutable release, and since
SEL-161 a pinned consumer runs its own link and moves only at its own trial. The pass phase still covers two stretches
that write nothing under the primary: the release step (it writes the releases home and `current`) and the reach
table's recording (it writes its scratch directory). `reads_and_writes.md` lists what a pinned consumer reads from the
primary and what each stretch writes.

## 3. Prior art

### Internal

- AD-037 ADDENDUM 05 (R17, and its measurement `docs/evidence/sel043/refusals_table.md`): a consumer waits only while
  what it reads can change; the gate and session phases were let through on that ground. This addendum applies the
  same ground to two stretches of `pass`. *Followed.*
- `seldon/release.py`'s header (SEL-114, AD-037 ADDENDUM 11): immutable versioned releases and one `current` link moved
  by `rename(2)` (the Capistrano and Debian-alternatives shape it names); a process reads `current` once. A reader of
  an immutable release needs no hold against the building of the next one. *Followed:* the release step does not
  hold a consumer that runs its own link. *Not departed from:* a follower runs `current`, which the step moves, so a
  follower is still held.
- AD-037 ADDENDUM 14 (R33): every gated consumer is pinned before `current` moves, so a promotion never moves a
  pinned consumer's link. This is what makes a pinned consumer safe during the step.
- internal receipt lines from `seldon prior-art search --internal`:

- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo seldon@55f7573de403a12afa173a79d68223dcab17e843 | hits docs/decisions/REGISTER.md:9
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo squiddy@1f9c2ff9a5abb1843844f40618d29cb79ebd3ed0 | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo icsp_notebook@233746f55e9a17d81b6d394d8c7111d95cb681a9 | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo hazbrief-mcp@9970cd554b6e317f817302f63c674d84ed47fa3b | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo aacps-ai-policy@5cdcad96afb34d692f8f38b1dc883e549c0bcffa | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo critical-thinking-ai@8e3d1052813302e287744346c1ff8989522fb830 | hits none
- internal receipt: query "station a producer lease phase pass release consumer pinned" | repo factory@4303d585bbe10f028cf3d1a52e4d096b47a0a813 | hits none

### External

The graph arms were searched for the filing's named source; neither holds it (the rows below are unrelated texts).

- graph receipt: query "synchronization of periodic timers random jitter interval" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows chen2023chatgpt#b210:66014-66444, chen2023chatgpt#b47:19592-20625, chen2023chatgpt#b207:65553-65747, arxiv_2104_03986#b119:48806-49009, arxiv_2104_03986#b62:25596-26243, arxiv_2104_03986#b68:27306-27840, lehman2020creativity#b84:34648-35506, lehman2020creativity#b127:65293-65759, lehman2020creativity#b158:85425-86660, doc_who_trs1033_annex4_1#b1542:417577-418245, doc_who_trs1033_annex4_1#b1092:319568-319975, doc_who_trs1033_annex4_1#b1237:346477-346700, arxiv_2406_14325#b114:62227-62814, arxiv_2406_14325#b62:32997-34668, arxiv_2406_14325#b148:72254-72428, zhang2026rlm#b232:120042-120311, zhang2026rlm#b145:67163-67673, zhang2026rlm#b21:8014-8476, liu2024lostmiddle#b168:52577-52700, liu2024lostmiddle#b134:43893-44030, liu2024lostmiddle#b68:21406-21738, amodei2016concrete#b80:43655-44082, amodei2016concrete#b87:46469-46592, amodei2016concrete#b310:111923-112086, nygard2011adr#b64:7424-7430, doc_omg_sysml_v2_1#b8525:1124306-1124580, doc_omg_sysml_v2_1#b4034:887715-887841, doc_omg_sysml_v2_1#b4036:887958-888623, doc_rfc9162_1#b210:34712-34856, doc_rfc9162_1#b492:87004-87177, doc_rfc9162_1#b300:51813-52278, doc_sw_openfasttrace_ug_use_cases_writing_a_specification#b35:4887-5014, nasa_oig_ig_12_012#b134:42006-42155, nasa_oig_ig_12_012#b158:60210-60851, doc_nasa_swe_072_1#b297:48101-48255, doc_nasa_swe_072_1#b784:131621-132888, doc_omg_kerml_1#b5204:805531-805683, doc_omg_kerml_1#b5191:805055-805297, doc_omg_kerml_1#b645:248134-248515, xiong2026alma#b188:73984-74296, xiong2026alma#b43:24551-24817, xiong2026alma#b100:48468-48730, yu2026multiagentmemory#b36:4119-4569, yu2026multiagentmemory#b49:7664-8528, doc_w3c_prov_o_1#b859:74895-74991, liang2026skillnet#b97:32747-33551, liang2026skillnet#b218:92874-93367, liang2026skillnet#b201:86509-87478, ilyas2022saga#b84:27911-28312, ilyas2022saga#b87:29259-30046, ilyas2022saga#b94:32003-32788
- graph receipt: query "synchronization of periodic timers random jitter interval" | graph library | release library_graph_20261203_sq178_relocate_2026-12-03.json sha256:c290ca440795e652234dac62f04630fdb3028b16a125a6390b14a9d397759e33 | rows lesson:2026-06-20_arXiv_2603_27277#p4:96:4623-4654, lesson:2026-05-09_arXiv_2605_06161#p15:246:2458-2547, lesson:2026-05-09_arXiv_2605_06161#p21:415:2523-2823, lesson:2026-05-09_arXiv_2605_06161#p21:413:2420-2471, lesson:2026-02-22_arXiv_2506_08012#p34:647:1479-1566, lesson:2026-02-22_arXiv_2506_08012#p9:220:3197-4328, lesson:2026-02-22_arXiv_2308_03688#p21:379:1382-1502, lesson:2026-03-13_arXiv_2603_10062#p2:71:3832-3858, lesson:2024-05-17_arXiv_2005_10505#p3:26:841-1013, lesson:2026-04-05_arXiv_2602_20021#p60:551:2822-3418, lesson:2026-04-05_arXiv_2602_20021#p6:44:3461-3976, lesson:2026-02-22_arXiv_2505_15155#p28:597:1245-1309, lesson:2026-02-22_arXiv_2505_15155#p28:594:1017-1160, lesson:2026-02-22_arXiv_2505_15155#p28:598:1311-1377, lesson:2026-02-22_arXiv_2506_07639#p4:144:1138-1159, lesson:2026-04-06_arXiv_2410_21680#p9:341:2809-3077, lesson:2026-04-06_arXiv_2410_21680#p16:554:4437-4833, lesson:2026-04-06_arXiv_2410_21680#p17:580:373-818, lesson:2026-04-12_arXiv_2407_08608#p5:116:3082-3982, lesson:2026-03-17_arXiv_2601_21123#p12:254:83-292, lesson:2026-03-17_arXiv_2601_21123#p12:259:691-896, lesson:2026-03-17_arXiv_2601_21123#p12:261:918-1178, lesson:2026-02-22_arXiv_2309_17179#p20:470:1967-2131, lesson:2026-02-22_arXiv_2309_17179#p18:414:81-694, lesson:2026-02-22_arXiv_2507_06261#p68:1043:234-252, lesson:2026-02-22_arXiv_2502_18836#p6:155:20-139, lesson:2026-02-22_arXiv_2502_18836#p16:467:3348-3609, lesson:2026-02-22_arXiv_2502_18836#p10:248:1416-1467, lesson:2026-07-15_arXiv_2003_02320#p13:181:7-28, lesson:2026-07-15_arXiv_2003_02320#p14:201:78-93, lesson:2026-07-15_arXiv_2003_02320#p104:1425:2893-3059, lesson:2026-02-22_arXiv_2503_02077#p16:603:676-836, lesson:2026-02-22_arXiv_2503_02077#p13:481:1523-2148, lesson:2026-02-22_arXiv_2406_01587#p8:200:3992-4609, lesson:2026-02-22_arXiv_2406_01587#p8:195:2865-2907, lesson:2026-02-22_arXiv_2406_01587#p8:194:2792-2863, lesson:2026-02-22_arXiv_2511_13288#p10:204:156-204, lesson:2026-02-22_arXiv_2511_13288#p10:209:1251-1592, lesson:2026-02-22_arXiv_2511_13288#p10:207:746-889, lesson:2026-05-09_arXiv_2602_22302#p33:543:552-772, lesson:2026-05-09_arXiv_2602_22302#p61:1053:1117-1243

### Named, not held (requires verification)

The task's Network is `none`; nothing was fetched. factory's Library (`scripts/library.py find`, 2026-12-10, 13,037
works) holds no copy.

- **Floyd and Jacobson 1994**, "The Synchronization of Periodic Routing Messages", IEEE/ACM Transactions on
  Networking 2(2), as the filing cites it: independent periodic timers of one period fall into step, and the remedy is
  a random part in each interval. *Not followed here:* it is about when the two timers fire, and this task may not
  change the launchd interval. It is what is left to weigh for the 11 of 16 refusals this addendum keeps.

## 4. Options

- **Chosen: narrow two named stretches, keep the rest of `pass`.** The recording takes the gate's phase (it writes
  what the gate writes: scratch only). The release step names a stretch on the `pass` lease that a pinned consumer
  passes and a follower does not. The lease keeps phase `pass` through the release step, so a reader that does not
  know the stretch field (a consumer on a release older than this one) holds as before: the change is fail-safe for
  old readers.
- **A new lease phase `release`.** Rejected: R17's reader treats every phase it does not list as not holding, so a
  follower or a consumer on an older release would be let through during a promotion it should wait for.
- **Narrow all of `pass` for a pinned consumer.** Rejected on the record: the other stretches commit `seldon.yaml`
  (a cadence), OODA addenda, task files and prior-art lines, which a pinned consumer reads from the primary
  (`reads_and_writes.md` (a)). 11 of the 16 fell there.
- **Keep R17 as it stands.** Rejected: 5 of 16 (2026-12-09) and 3 of 8 (2026-12-10) refusals were for a stretch
  that changed nothing the refused consumer reads, and the recording, once the dispatcher runs it, would refuse every
  consumer for about 45 minutes.
- **A random part in the launchd interval (the filing's source).** Not this task's to build (its "What not to do").

## 5. Ruling, as amended

<a id="AD-037-R17-SEL-218-1"></a>Amendment 16.1, of AD-037-R17: The scheduled run's re-record of the reach table runs its recording and builds its table in the `gate` phase, at call site `reach_record`, with the recorder's progress log as the gate's log; only the table's copy into the primary checkout and its commit are in `pass`. Like the gate, the recording holds no consumer, pinned or not, unless its task writes the consumer by path.

<a id="AD-037-R17-SEL-218-2"></a>Amendment 16.2, of AD-037-R17: Within the `pass` phase, the producer's lease names a stretch while its release step runs (build, pin, smoke, promote, retain); the phase stays `pass`. That stretch does not hold a consumer that runs its own release link (SEL-161), because the step writes nothing under the producer's primary checkout and does not move that link; it holds a consumer with no link, whose next process runs the `current` the step moves. A link that is not a release reads as no link. Every other stretch of `pass`, the `merge` phase, and a lease that records no phase hold every consumer as before.

R17's statement as amended: Station (a) shall hold a consumer on a producer's lease only while the producer can be
changing what the consumer reads: in the producer's merge phase, in its pass phase except its release stretch for a
consumer pinned to a release, when the lease records no phase, and in any phase while the producer's task writes, by
path, the consumer or a repository the consumer reads; the reach table's recording is in the gate phase.

## 6. Monitoring

The number: factory's passes refused `environment_in_flight` naming seldon in phase `pass`, per day, read with
`docs/evidence/diag007/tools/refusals.py` over factory's pass log (16 of 64 on 2026-12-09). Predicted after this
release reaches factory: about two thirds of the day's count at the same release frequency, and no refusal whose held
lease shows `stretch: release` while factory has a consumer link (`replay.md` section 4 states the refutations). A
sensor, not a stop: nothing new rings.

## 7. Not in this addendum

- The 11 of 16 refusals in other pass work, and the timers' phase. Left to a task of its own (section 3).
- `seldon models refresh` commits the model lock, which pinned consumers read, under no lease (`reads_and_writes.md`).
  Nothing on record was refused or harmed by it.
- When the scheduled run comes due (AD-034-R38 as amended), and the merge phase's hold.
