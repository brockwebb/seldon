# SEL-169: how the field selects the tests a code change needs, and what seldon's suite measured

**Date:** 2026-12-06. **Task:** SEL-169 Part A, as ADDENDUM 01 changes it: research first, no build. **Status:** research
note. It holds no ruling and changes no code. The design is written after the operator has read this; the build is
its own task.
**Evidence:** `docs/evidence/sel163/` (`README.md` lists every tool, input and output).

## 0. In plain words

- **The pattern has a name and a standard shape.** It is regression test selection, called test impact analysis in
  industry. For each change, run the tests whose result can depend on it. Learn which tests depend on what by
  recording what each test executes and reads. Run everything when a change touches something the record cannot
  reason about. Run everything on main on a schedule anyway. Google, Microsoft, Datadog, pytest-testmon and the
  research tools Ekstazi and NameRTS all share this shape. The details are in section 3.
- **seldon built half of it.** SEL-041 and SEL-055 built the second half: the full suite runs on main on a schedule,
  and declared slices cover changes that are not code. They never built the first half, a record of what each test
  executes. So every code change still falls back to the whole suite. That fallback is the waste.
- **The tool was rejected for the wrong reason, not a wrong one.** SEL-041 measured pytest-testmon. It missed 39 of
  41 test files that reach code through `git commit` hooks, and it was rejected. The cause was never looked for. It
  is in testmon's code: version 2.3.1 has a subprocess path (`setup_subprocess`) that nothing calls, so it never
  measures a child process. coverage.py itself measures child processes. A recorder built on coverage.py, with one
  pytest process per test file, sees the hook code that testmon missed.
- **Measured here** (sections 4 to 6): testmon still misses every test that reaches code through a child process, for the reason in its code. A recorder that measures child processes, with one pytest process per test file, ran all 321 test files in about 90 minutes. Against seeded faults judged by the whole suite it missed none of the 22 that broke a test (section 6). testmon missed 9 of them. But over the 85 code changes merged in the last 7 days, the median change still selects 78% of the suite's test-seconds under the best reading. Most test files drive a whole dispatcher pass, so a change to that pass reaches most of them. Over the week, the best reading would have run about 65% of the test time the whole suite ran.
- **What this means for the design** (section 7): A record of this kind is safe enough to select from, but for most of seldon's changes it would not shorten the merge-time gate by much. The task's second stop condition holds: the median change selects more than half the suite. So Part B was not built. The functions that make plans wide are named in section 6. What would move the number further is not a better selection technique. It is either the suite's shape (tests that run a whole dispatcher pass to check one function), or the field's other lever: a time budget before merge and the whole suite after it, which seldon's R38 and R39 already provide. Choosing between those is a trade of waiting time against how late a failure is found. That is the operator's call (section 7, question c).

## 1. Step 0: what the fixes already landed were built on

From the record only (task files, RESULTs, AD-034 ADDENDUM 12 and 13, factory's FAC-312). "Held" means a copy in a
library graph was read. "Name" means the source was cited but not read.

| fix | prior art cited | backed by | cause it removed | cause it left |
|---|---|---|---|---|
| SEL-041 (AD-034 ADDENDUM 12, R29 to R37, 2026-11-21) | Fowler, "The Rise of Test Impact Analysis" | the web page, fetched by the Desktop thread | a documents-only change running the whole suite. Slices declare which tests a path needs. | every code change still runs the whole suite. The note says so (R30, evidence 3): "seldon's code is not sliced". |
| | pytest-testmon package page | the page, and a measurement (Part C) | (measured and rejected: 39 of 41 hook-reached test files missed) | **why** testmon missed them was not examined. Its subprocess path is dead code (section 4.1). |
| | Memon et al. 2017 (Google TAP) | name only: `memon2017tap#meta`, metadata only, "not read" | | |
| | Gligoric et al. 2015 (Ekstazi); Elbaum, Rothermel and Penix 2014 | name only: "not read: this task's network allowlist is pypi.org alone" | | |
| | Saltzer and Schroeder 1975, fail-safe defaults | as AD-034 ADDENDUM 11 cites it | R32: an undeclared path runs everything | |
| SEL-055 (AD-034 ADDENDUM 13, R38 to R40, 2026-11-27) | Rothermel and Harrold 1997, safe selection | "cited from memory" | the daily full run charged to whichever task merged next. It now runs on main on a schedule, and a red main closes merges (R38, R39). | "A one-line code change still runs the whole suite ... No safe way to select tests for code exists in either suite yet." |
| | Memon et al. 2017 (TAP) | squiddy DN-043's reading under a web receipt; the library copy metadata only | R38's split: selection at merge, everything on a schedule | |
| | Bazel affected targets; Chromium tree closure | "cited from memory" | R39's closure | |
| | testmon as SEL-041 and hazbrief HB-230 measured it | seldon's and hazbrief's own measurements | (code selection set aside) | the same open cause as above |
| FAC-312 (factory, 2026-12-06) | Gligoric 2015 (Ekstazi), safe selection and file dependencies recorded at run time | **held**: `gligoric2015phd`, quoted at named spans | a factory check-in running its whole suite. Slices come from a run-time record of reads, not a hand list. | factory's code changes still run the whole suite. That was out of its scope. |
| | Memon 2017; "Catch Flakes On Main" (matklad) | name only: "requires verification" | | |

The answer to "were these researched" is this. SEL-041 and SEL-055 cited the right field, but the papers were names
or memory. The one measurement (testmon) was taken as a verdict on the whole approach, not as a defect to diagnose.
FAC-312 was the first fix to read a held copy, and the first to record dependencies at run time. That is the
technique the field uses. It applied it to data files only.

## 2. Prior art

### External

Held copies in factory's library graph (`factory/factory-kg`), read for this note by extracting text from the held
PDFs (`factory/corpus/inbox/<id>.pdf`). Quotes are verbatim, with the page of the PDF. Read by a subagent of this
session, whose report is kept in `docs/evidence/sel163/papers.md`.

- **The problem and its safety condition.** Yoo and Harman, "Regression Testing Minimisation, Selection and
  Prioritisation: A Survey" (`yoo2010rtsurvey`; the held copy is a pre-print draft): "Given: The program, P, the
  modified version of P, P′, and a test suite, T. Problem: Find a subset of T, T′, with which to test P′" (p.4). A
  safe technique selects every "modification-traversing test case" (p.15). That holds only under the
  "Controlled-Regression-Testing Assumption": everything but the code is kept constant (p.14).
- **Selection by files each test touched at run time (Ekstazi).** Gligoric, "Regression Test Selection: Theory and
  Practice", PhD dissertation, UIUC 2015 (`gligoric2015phd`): "Ekstazi computes for each test entity ... what files it
  depends on; the files can be either executable code ... or external resources (e.g., configuration files). A test
  need not be rerun in the new revision if none of its dependent files changed" (p.20). Its stated limit is the one
  seldon hit: "Ekstazi is unsafe if tests execute unmanaged code or access network. In other words, Ekstazi does not
  collect dependencies outside of a JVM process" (section 3.2.4). Cost: "Ekstazi on average roughly halves their
  testing time" for suites over a minute (p.65).
- **Static selection is unsafe more often than dynamic.** Legunsen et al., "An Extensive Study of Static Regression
  Test Selection in Modern Software Evolution", FSE 2016 (`legunsen2016staticrts`): class-level static selection is
  "comparable to Ekstazi ... but at the risk of being unsafe sometimes", and method-level static selection "performs
  rather poorly" (p.1). Tests selected: Ekstazi 20.6%, class-level static 29.4%, method-level static 43.8% (p.5).
- **Python specifically: selection by function, not file.** Wang, Pradel and Liu, "Names Are All You Need: Effective
  and Safe Regression Test Selection for Python", 2026 (`pyrts2026names`, arXiv:2605.25356). It found seldon's problem
  in other projects: "a single test file imports 83.27% of source files, and 80.92% of source files are imported by
  every test file" (p.15). It names the consequence for coverage-based selection: "Because eager importing executes
  substantial global code during test initialization, many tests exhibit broad coverage even without semantic
  dependence. As a result, changes to the global code force the re-execution of most tests" (p.2). File-level
  selection on Python saved "7.42% test reduction and 3.10% time reduction" (p.15). Function-level selection skipped
  69.90% of test files and cut testing time by 45.59% (p.1), with 10.04% overhead (p.16). It was unsafe on 2 commits of
  about 500 (99.6% safe, p.14): one test-order interference, one callback from library code. It does not model `eval`
  and `exec` (p.18). It does not mention subprocesses.
- **Selection by the build graph, everything in batches (Google TAP).** Memon et al., "Taming Google-Scale Continuous
  Testing" (`memon2017googletesting`): TAP computes "all test targets that directly or indirectly depend on the
  modified files; these are called AFFECTED test targets" (p.3). It runs affected targets in batches at milestones,
  "typically cut every 45 minutes during peak development time" (p.1). Google did not record coverage: "We could not
  run a code instrumenter at each milestone on the massive codebase ... this would impose too large an overhead to be
  practical" (p.2). That reason is one of scale. At seldon's scale, the recording run is measured in section 5.
- **Selection by history before submit, everything after (Google, earlier).** Elbaum, Rothermel and Penix,
  "Techniques for Improving Regression Testing in Continuous Integration Development Environments", FSE 2014
  (`elbaum2014cirts`): pre-submit selection takes suites that failed recently, have not run recently, or are new
  (p.5). Post-submit testing is the safety net. Selection "can cause delays in failure finding" (p.5).
- **What makes any selection unsafe besides code: test order and shared state.** Zhang et al., ISSTA 2014
  (`zhang2014testindependence`): "If the suite contains an order-dependent test, then prioritization or selection
  can introduce test failures" (p.1). Bell et al., ESEC/FSE 2015 (`bell2015electrictest`), and Gyori et al., ISSTA
  2015 (`gyori2015pollution`), find and measure such dependencies. Luo et al., FSE 2014 (`luo2014flakytests`): "73K
  out of 1.6M (4.56%) test failures were caused by flaky tests" at Google (p.1).
- **Concurrent changes still need a check after merge.** Ananthanarayanan et al., "Keeping Master Green at Scale",
  EuroSys 2019 (`ananthanarayanan2019green`): pre-submit testing "solely focuses on individual changes, and does not
  consider concurrent changes".
- **coverage.py's subprocess measurement.** coverage.py 7.13.4 as installed, read in its source
  (`coverage/patch.py`): `[run] patch = subprocess, _exit, execv` makes child processes measured and saves data on
  `os._exit` and `exec`. Its documentation page "Measuring subprocesses" carries squiddy DN-061's web receipt
  (2026-11-15). Not fetched here.
- **pytest-testmon 2.3.1**, read in its installed source (`testmon/testmon_core.py`) and its package metadata. Section
  4.1 has what the code shows.

Leads from ADDENDUM 01's web search that this task could not read (no network). Each is **requires verification**:
Microsoft's Test Impact Analysis (impacted tests, plus previously failing tests, plus new tests; a fallback to every
test; a full run at a set period), Datadog's Test Impact Analysis ("tracked files" force every test; misses documented
for library dependencies, compiler options, external services and data files), Bazel's `rdeps` query, Meta's
predictive test selection (a learned model, for a repository far larger than seldon's), and Fowler's overview. Section
9 lists the hostnames.

The library arm searched factory's graph, which holds the copies quoted above (receipts below). Every quote above is from a row these searches returned, read in the held PDF.

- library receipt: query "Ekstazi file dependencies checksum" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows gligoric2015phd#b543:211943-212127, gligoric2015phd#b312:109418-110319, gligoric2015phd#b319:112531-113154, legunsen2016staticrts#b23:5842-6705, legunsen2016staticrts#b72:27556-28763, legunsen2016staticrts#b122:86628-86853, rec_claude_ai_export_98ab70eb4f21#b862:77638-77692, rec_hazbrief_mcp_d965e4222f95#b21:3108-3223, rec_seldon_08dcd3100f13#b11:4621-5172, rec_claude_ai_export_d26363e32f87#b624:79346-79574, rec_seldon_cc8b33069454#b15:4800-5109, rec_seldon_cc8b33069454#b45:18112-18253, rec_seldon_cc8b33069454#b46:18254-18396, rec_claude_ai_export_63a02d53d7ea#b291:27969-28026, rec_claude_ai_export_63a02d53d7ea#b677:70834-71144, mokhov2018buildsystems#b25:4852-4923, mokhov2018buildsystems#b72:17634-18278, rec_claude_ai_export_7144acaa6f24#b1283:158426-158662, rec_claude_ai_export_7144acaa6f24#b1291:159724-160633, rec_claude_ai_export_09ad73c97530#b553:58729-58809, beads_readme#b38:6504-6599, rec_claude_ai_export_9befbadd1cd0#b156:10944-11031, rec_hazbrief_mcp_300c9f8c7549#b4:759-1289, pyrts2026names#b64:25218-25677, pyrts2026names#b153:74810-76807, rec_claude_ai_export_0c57884a486a#b160:13544-13641, rec_claude_ai_export_7fce64bb091e#b111:18801-18902, rec_claude_ai_export_22e43fd79bda#b56:11964-12509, rec_seldon_773968a0bbb8#b28:4154-4306, rec_claude_ai_export_1aaceda10db8#b818:58389-58492
- library receipt: query "TAP affected tests dependency graph presubmit" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows memon2017googletesting#b58:22258-22835, memon2017googletesting#b37:14223-15162, memon2017googletesting#b38:15164-15687, rec_factory_aa6ed2f3a800#b3:1207-1446, rec_squiddy_bd4996a81dfd#b22:3843-4293, rec_claude_ai_export_4527a2cdb64d#b295:35244-35370, rec_claude_ai_export_4527a2cdb64d#b101:15467-15505, rec_claude_ai_export_4527a2cdb64d#b22:5539-5637, rec_claude_ai_export_fd758c775a2c#b129:29980-30142, rec_claude_ai_export_fd758c775a2c#b248:44107-44269, gligoric2015phd#b431:162848-163771, gligoric2015phd#b236:74722-75263, gligoric2015phd#b238:75773-76475, ananthanarayanan2019green#b114:35534-35795, ananthanarayanan2019green#b33:9735-10406, ananthanarayanan2019green#b113:35236-35532, luo2014flakytests#b141:57819-57992, luo2014flakytests#b112:46928-47274, luo2014flakytests#b142:57994-58202, rec_claude_ai_export_63a02d53d7ea#b404:37802-38249, bell2015electrictest#b84:41985-42444, bell2015electrictest#b111:59648-59864, bell2015electrictest#b112:59866-60284, lam2015testscollide#b4:730-979, lam2015testscollide#b13:3692-4548, lam2015testscollide#b208:71233-71577, legunsen2016staticrts#b22:5727-5840, legunsen2016staticrts#b20:4339-4793, legunsen2016staticrts#b110:79915-81490, zhang2014testindependence#b32:8851-10034, zhang2014testindependence#b39:11352-11681, zhang2014testindependence#b211:70273-70848, elbaum2014cirts#b46:18505-19139, rec_squiddy_74bec0263e9a#b129:14985-15023, rec_claude_ai_export_b9f085fad4a3#b46:2603-2633, gyori2015pollution#b15:4387-4432, gyori2015pollution#b148:68853-69410, gyori2015pollution#b5:1946-2558, rec_claude_ai_export_9ff96671d612#b28:1765-1835, rec_claude_ai_export_4cfa6822735d#b214:19571-19617, rec_claude_ai_export_4cfa6822735d#b163:15135-15171, rec_claude_ai_export_a15a7018d46f#b673:68119-68130, rec_claude_ai_export_a15a7018d46f#b622:64772-64808, rec_claude_ai_export_a15a7018d46f#b648:66359-66400
- library receipt: query "dynamic dependencies subprocess child process test selection" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows gligoric2015phd#b277:93063-93119, gligoric2015phd#b658:239793-239943, gligoric2015phd#b543:211943-212127, memon2017googletesting#b154:47124-47349, memon2017googletesting#b120:37008-37649, memon2017googletesting#b126:38612-39054, pyrts2026names#b186:83922-84146, pyrts2026names#b199:86663-86933, pyrts2026names#b217:90429-90678, ananthanarayanan2019green#b213:63979-64187, ananthanarayanan2019green#b176:56571-57026, legunsen2016staticrts#b145:93189-93334, legunsen2016staticrts#b24:6707-7547, legunsen2016staticrts#b21:4795-5725, rec_claude_ai_export_e7520781020e#b116:21409-21905, rec_squiddy_3db491973e3a#b39:13165-13677, rec_squiddy_fe4d8de66ce7#b78:10391-10509, rec_hazbrief_mcp_53fb3680f98f#b19:4901-5297, rec_hazbrief_mcp_53fb3680f98f#b17:4326-4579, rec_claude_ai_export_1aaceda10db8#b506:40155-40204, rec_claude_ai_export_1aaceda10db8#b657:50001-50045, rec_claude_ai_export_1aaceda10db8#b558:43352-43382, rec_claude_ai_export_f5242e5c98e0#b166:20604-20675, bell2015electrictest#b112:59866-60284, bell2015electrictest#b19:7097-8016, bell2015electrictest#b132:72821-73228, rec_seldon_08dcd3100f13#b11:4621-5172, lam2015testscollide#b13:3692-4548, lam2015testscollide#b108:41840-42336, lam2015testscollide#b120:46100-46624, rec_squiddy_744935c15107#b77:10348-10479, rec_hazbrief_mcp_d1d28343452d#b77:14550-14734, rec_claude_ai_export_8731a0e69a9d#b145:202197-202234, rec_claude_ai_export_36a44e84f941#b1643:272958-273206, rec_claude_ai_export_671f70a8c4bb#b622:81932-82180, rec_claude_ai_export_7f10ef3e0df2#b384:80733-80981
- library receipt: query "keeping master green speculative build" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows ananthanarayanan2019green#b0:0-29, ananthanarayanan2019green#b7:1459-1803, ananthanarayanan2019green#b4:261-1081, juloori2025ci#b194:47280-47578, juloori2025ci#b72:20103-20346, juloori2025ci#b10:2876-3371, rec_squiddy_01e560d9104b#b42:6213-6299, rec_squiddy_01e560d9104b#b26:4463-4623, rec_squiddy_01e560d9104b#b25:4297-4462, rec_squiddy_c5835bf2480b#b0:0-113, rec_claude_ai_export_a9753372b53b#b220:55456-55541, rec_claude_ai_export_a9753372b53b#b177:44627-44875, rec_claude_ai_export_a9753372b53b#b33:8522-8680, rec_claude_ai_export_686c7452339e#b89:32451-32506, rec_arnold_85b4eda912b8#b14:3925-4350, rec_squiddy_1a2b705a3c83#b2:110-315, rec_claude_ai_export_129a0323bf4b#b410:117490-117673, rec_claude_ai_export_44d3bf1d2634#b857:225346-225415, rec_claude_ai_export_44d3bf1d2634#b916:238008-238167, rec_squiddy_590cd68fc24a#b3:513-624, rec_claude_ai_export_8436c31fa363#b746:93092-93157, rec_claude_ai_export_8436c31fa363#b734:91530-91599, rec_claude_ai_export_8436c31fa363#b737:91697-91786, rec_claude_ai_export_f2c4855a25df#b515:132369-132459, rec_claude_ai_export_2b92dc5c0ebd#b820:100079-100104, rec_claude_ai_export_dbf8e8c505b2#b1667:361535-361568, rec_claude_ai_export_dbf8e8c505b2#b1675:361855-361887, rec_claude_ai_export_edc8eab4cdcd#b2118:386527-386560, rec_claude_ai_export_edc8eab4cdcd#b2126:386849-386881, rec_claude_ai_export_edc8eab4cdcd#b2087:384854-384896, rec_claude_ai_export_77dc9a28bbf4#b70:17106-17650, rec_claude_ai_export_83ca8e0ac41d#b737:104076-104143, rec_claude_ai_export_8a8ab7b3f11f#b276:51281-51548, rec_claude_ai_export_f10f8a917f3e#b44:10341-10870, rec_claude_ai_export_f10f8a917f3e#b50:11312-11664
- library receipt: query "safe regression test selection dependencies of each test" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows gligoric2015phd#b156:38673-38740, gligoric2015phd#b721:250022-250164, gligoric2015phd#b737:252409-252598, legunsen2016staticrts#b163:95551-95670, legunsen2016staticrts#b145:93189-93334, legunsen2016staticrts#b162:95423-95549, yoo2010rtsurvey#b621:171507-171664, yoo2010rtsurvey#b599:167170-167337, yoo2010rtsurvey#b597:166805-166943, elbaum2014cirts#b171:66955-67122, elbaum2014cirts#b33:11567-11890, elbaum2014cirts#b104:41901-42164, pyrts2026names#b205:87970-88153, pyrts2026names#b186:83922-84146, pyrts2026names#b6:2394-2591, ananthanarayanan2019green#b234:67335-67524, ananthanarayanan2019green#b213:63979-64187, ananthanarayanan2019green#b207:62453-62658, memon2017googletesting#b155:47351-47545, memon2017googletesting#b154:47124-47349, memon2017googletesting#b120:37008-37649, lam2015testscollide#b195:65255-65749, lam2015testscollide#b35:11420-11749, lam2015testscollide#b215:72900-73046, zhang2014testindependence#b204:66460-66683, zhang2014testindependence#b268:79023-79177, zhang2014testindependence#b225:73700-73846, gyori2015pollution#b3:277-1066, gyori2015pollution#b149:69412-69939, gyori2015pollution#b148:68853-69410, rec_squiddy_3db491973e3a#b18:4702-4858, rec_squiddy_3db491973e3a#b16:4405-4552, rec_squiddy_3db491973e3a#b17:4553-4701, rec_squiddy_5b8d90d2d8b6#b44:24707-25000, bell2015electrictest#b172:82442-82598, bell2015electrictest#b125:68755-69676, bell2015electrictest#b148:77347-77494, rec_claude_ai_export_acaae4d7d67a#b170:46871-47027, rec_claude_ai_export_b425beec2c7d#b295:40228-40325, rec_claude_ai_export_d5ce2660e1a1#b263:40974-41053, rec_hazbrief_mcp_2605206b7e64#b18:2713-2856, kim2025scaling#b194:94904-95841, rec_claude_ai_export_b9f085fad4a3#b256:21942-22025, rec_claude_ai_export_1886739d4033#b288:51803-51911, rec_claude_ai_export_1886739d4033#b352:62131-62229
- library receipt: query "test impact analysis" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows rec_claude_ai_export_4527a2cdb64d#b61:9600-9778, rec_seldon_08dcd3100f13#b14:5530-5669, rec_seldon_08dcd3100f13#b9:3135-4153, rec_claude_ai_export_502e9db7c953#b455:96563-96588, rec_claude_ai_export_073397a59eb6#b1440:185772-185803, rec_claude_ai_export_6312b5cddc68#b107:7639-7664, rec_claude_ai_export_6312b5cddc68#b277:21051-21090, rec_claude_ai_export_6312b5cddc68#b290:22221-22261, rec_claude_ai_export_759790bb0f4f#b814:194441-194466, rec_claude_ai_export_4f38ade76744#b129:8510-8541, rec_claude_ai_export_d45abfe2d079#b557:129570-129595, rec_claude_ai_export_7144acaa6f24#b48:1714-1745, rec_claude_ai_export_b7b114a035ed#b814:260056-260087, rec_claude_ai_export_0d3b718184f9#b434:85045-85071, rec_claude_ai_export_1b5a76c4c96f#b317:43527-43551, gligoric2015phd#b728:251168-251312, gligoric2015phd#b705:247233-247453, gligoric2015phd#b560:220120-220595, rec_claude_ai_export_63a02d53d7ea#b481:45860-45915, rec_claude_ai_export_63a02d53d7ea#b562:58287-58470, rec_claude_ai_export_63a02d53d7ea#b519:48920-49103, rec_seldon_0cf10d532b23#b14:1697-1719, rec_claude_ai_export_cc13e4e9fd68#b2280:411747-411786, rec_claude_ai_export_cc13e4e9fd68#b2293:412921-412961, rec_claude_ai_export_cc13e4e9fd68#b3200:623670-623709, yoo2010rtsurvey#b610:169560-169803, yoo2010rtsurvey#b217:79509-80160, yoo2010rtsurvey#b124:44758-45328, rec_claude_ai_export_f5c1ddd01e16#b564:75238-75312, rec_claude_ai_export_83aea8be05e2#b1557:345915-345962, rec_claude_ai_export_83aea8be05e2#b2324:398594-398641, rec_claude_ai_export_83aea8be05e2#b3351:485348-485395, rec_claude_ai_export_34f2f4507dee#b230:16996-17105
- library receipt: query "tests that run after submission batched" | graph factory/factory-kg | release factory_kg_graph_20261205_held32_2026-12-05.json sha256:e5ebdbe132c032b1296a565a155d1fd84b01b1180df9568cfcaff06c36d6e641 | rows deerflow_readme#b666:248858-249194, rec_ai_readiness_kg_0e82bbb32ba3#b9:4530-4758, rec_claude_ai_export_f0503fe67207#b175:30736-30812, rec_hazbrief_mcp_2dfb5deabdcb#b13:2212-2490, rec_claude_ai_export_cb6ac625e1d8#b316:64303-64319, rec_squiddy_dafd67c90cb6#b129:21436-21655, rec_claude_ai_export_4f8f1f026ea6#b891:503402-503446, rec_seldon_e79e3ec6b1c8#b2:225-804, rec_seldon_e79e3ec6b1c8#b5:1023-1584, ananthanarayanan2019green#b33:9735-10406, ananthanarayanan2019green#b175:56149-56569, rec_hazbrief_mcp_c3d0be2c1ab9#b7:713-866, rec_claude_ai_export_f8feb60c5aa4#b178:52073-52533, rec_hazbrief_mcp_08a9a997631a#b25:5749-5908, juloori2025ci#b180:43567-44340, juloori2025ci#b29:10981-11546, rec_hazbrief_mcp_300c9f8c7549#b53:15679-15857, elbaum2014cirts#b116:46631-47326, elbaum2014cirts#b136:55765-57179, elbaum2014cirts#b76:30144-30758, rec_hazbrief_mcp_b002511e3d3a#b38:8812-8905, rec_claude_ai_export_3fe005612037#b1280:401062-402020, rec_claude_ai_export_8b80a6039fe3#b297:94891-95109, rec_claude_ai_export_8b80a6039fe3#b123:38508-38716, rec_claude_ai_export_c366f3169dc6#b857:126677-127219, rec_claude_ai_export_c366f3169dc6#b139:23551-23799, rec_claude_ai_export_c366f3169dc6#b381:59496-59608, rec_hazbrief_mcp_6d32aa72d322#b22:6791-6884, rec_hazbrief_mcp_6d32aa72d322#b16:4828-5010

### Internal

The internal arm searched the operator's repositories for the field's names and for the mechanism (receipts below). Its hits are the record this section lists after the receipts.

- internal receipt: query "regression test selection" | repo seldon@b701adfc994b8cec1d0995fb96bd77851ad71454 | hits docs/design/AD-034_ADDENDUM_12_the_gate_runs_what_a_change_touched_and_the_whole_suite_only_at_declared_points.md:69, docs/design/AD-034_ADDENDUM_12_the_gate_runs_what_a_change_touched_and_the_whole_suite_only_at_declared_points.md:65, docs/design/AD-034_ADDENDUM_13_the_full_suite_runs_on_main_on_a_schedule_and_its_red_closes_the_merges_that_can_change_a_test.md:55
- internal receipt: query "regression test selection" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits docs/design/2026-11-14_DN-061_a_pass_is_one_random_order_run_and_more_orders_are_a_search_not_a_gate.md:39, docs/design/2026-11-14_DN-060_the_record_pass_runs_its_seeds_side_by_side_and_shows_a_pass_in_flight.md:98, docs/design/2026-11-14_DN-060_the_record_pass_runs_its_seeds_side_by_side_and_shows_a_pass_in_flight.md:86
- internal receipt: query "regression test selection" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "regression test selection" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "regression test selection" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits docs/genai_seam_map.md:36
- internal receipt: query "regression test selection" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits docs/2026-07-25_labnote_triage-decision-log-and-tevv-correction.md:266, docs/tevv/context/B1.txt:3, docs/tevv/context/B3.txt:3
- internal receipt: query "regression test selection" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "regression test selection" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "regression test selection" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "regression test selection" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "regression test selection" | repo factory@bbb69b2deda06d099fb4cf2a4785936f05b0b5a5 | hits docs/design/2026-11-30_DN-011_a_path_no_slice_names_in_hazbrief.md:176, docs/design/2026-11-30_DN-011_a_path_no_slice_names_in_hazbrief.md:96, docs/design/2026-11-30_DN-011_a_path_no_slice_names_in_hazbrief.md:193
- internal receipt: query "test impact analysis" | repo seldon@b701adfc994b8cec1d0995fb96bd77851ad71454 | hits docs/design/AD-034_ADDENDUM_12_the_gate_runs_what_a_change_touched_and_the_whole_suite_only_at_declared_points.md:65, docs/design/AD-034_ADDENDUM_12_the_gate_runs_what_a_change_touched_and_the_whole_suite_only_at_declared_points.md:40, docs/decisions/REGISTER.md:9
- internal receipt: query "test impact analysis" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits docs/design/2026-11-14_DN-060_the_record_pass_runs_its_seeds_side_by_side_and_shows_a_pass_in_flight.md:98
- internal receipt: query "test impact analysis" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits docs/research/2026-08-21_v03_phase2_harvest.md:66, docs/research/pilot_extraction_summary.md:79
- internal receipt: query "test impact analysis" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits docs/design/DN-004/evidence/evidence/inventory_counts.txt:34
- internal receipt: query "test impact analysis" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits docs/v7_a3_approval_sheet.md:32
- internal receipt: query "test impact analysis" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits docs/tevv/context/B1.txt:3, docs/tevv/context/A2.txt:1, docs/tevv/context/C1.txt:1
- internal receipt: query "test impact analysis" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "test impact analysis" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "test impact analysis" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "test impact analysis" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "test impact analysis" | repo factory@bbb69b2deda06d099fb4cf2a4785936f05b0b5a5 | hits docs/se/strs.md:84
- internal receipt: query "testmon" | repo seldon@b701adfc994b8cec1d0995fb96bd77851ad71454 | hits docs/design/AD-034_ADDENDUM_12_the_gate_runs_what_a_change_touched_and_the_whole_suite_only_at_declared_points.md:40, docs/design/AD-034_ADDENDUM_13_the_full_suite_runs_on_main_on_a_schedule_and_its_red_closes_the_merges_that_can_change_a_test.md:17, docs/decisions/register/00373_seldon-ad-034-r30_accept.yaml:1
- internal receipt: query "testmon" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits docs/design/2026-11-14_DN-061_a_pass_is_one_random_order_run_and_more_orders_are_a_search_not_a_gate.md:58, docs/design/2026-11-14_DN-061_a_pass_is_one_random_order_run_and_more_orders_are_a_search_not_a_gate.md:72
- internal receipt: query "testmon" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "testmon" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "testmon" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "testmon" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "testmon" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "testmon" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "testmon" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "testmon" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "testmon" | repo factory@bbb69b2deda06d099fb4cf2a4785936f05b0b5a5 | hits handoffs/2026-11-24_FCT-2_to_FCT-3_after_hazbrief.md:10, handoffs/2026-11-24_FCT-2_to_FCT-3_after_hazbrief.md:29, docs/gaps.md:6
- internal receipt: query "COVERAGE_PROCESS_START" | repo seldon@b701adfc994b8cec1d0995fb96bd77851ad71454 | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits docs/design/2026-11-14_DN-061_a_pass_is_one_random_order_run_and_more_orders_are_a_search_not_a_gate.md:72
- internal receipt: query "COVERAGE_PROCESS_START" | repo ai-readiness-kg@82a50596a7e8094f73f35999c1aaaa637009b4b6 | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo arnold@d7c0e9e0e843b24b7fee88980ee175beac247a4a | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo icsp_notebook@6307e3ec036090279c1c47e5048c82f7ab245830 | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo wintermute@2a78c392f4d998227d2433338ea45aee82c67f1e | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo workbench-audit@tree:c03bc86f0e4d7087c6f9cc417ee42ef66f7bc07268d5316448b4344c744b5412 | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo hazbrief-mcp@b0c6a0b87c229e49a0c697a61b160b6b3336cd2a | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo aacps-ai-policy@ab6f538e68722e9e3b1e2b6683a923003d66fc6a | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo critical-thinking-ai@f8d1bfffc990ef5956cdbd4616ba96575aa66dee | hits none
- internal receipt: query "COVERAGE_PROCESS_START" | repo factory@bbb69b2deda06d099fb4cf2a4785936f05b0b5a5 | hits none

What the record already held, and what this note takes from it:

- **seldon AD-034 ADDENDUM 12 and 13** (R29 to R40): the second half of the pattern (declared slices, R31's changed and
  failed tests, R32's fail-safe fallback, the scheduled full suite on main, the closure). This note keeps all of it.
  R30 already reserves `dispatch.gate.coverage_map` for a measured arm. It accepts `none` only, until an arm passes
  "seeded changes whose covering test must be selected every time, under the project's own xdist and subprocess use".
  Section 6 is that measurement.
- **SEL-041's testmon evidence** (`docs/evidence/sel041/testmon/`): the 39-of-41 result, reproduced and diagnosed in
  section 4.
- **factory FAC-312's recorder** (`factory/docs/evidence/fac312/tools/hook/sitecustomize.py`): a `sitecustomize`
  module on `PYTHONPATH` records the reads of the pytest process and of every Python child. This note's recorder is
  that file, extended to start coverage.py in each child (`docs/evidence/sel163/tools/hook/sitecustomize.py`).
- **squiddy DN-061** holds web receipts for coverage.py's subprocess and contexts pages and for testmon's "determining
  affected tests" page (2026-11-15).
- **factory DN-011** already cites `pyrts2026names` for why `src` stays full in hazbrief. This note measures whether
  that holds for seldon.

## 3. The pattern, as the field states it

| part | what the sources do | what seldon has today |
|---|---|---|
| a record of what each test depends on | recorded by running the tests (Ekstazi: files; testmon, Microsoft, Datadog: coverage; NameRTS: names at run time), or read from declared build dependencies (Bazel, TAP) | declared slices for non-code paths. Nothing for code. |
| selection | tests whose record intersects the change, plus new tests, plus recently failing tests | R31: changed tests and last-failed tests. Code changes: everything. |
| what forces everything | changes the record cannot see: build files, shared global code (NameRTS's `*` names), "tracked files" (Datadog) | R32: conftest, gate configuration, `full_paths`, any path no slice names |
| where everything still runs | after merge, batched (TAP milestones, Elbaum's post-submit), or at a set period (Microsoft) | R38: on main, on a schedule. R39: a red main closes merges. |
| known misses | out-of-process code (Ekstazi), test order (Zhang, Bell, Gyori), flaky tests (Luo), library callbacks and `eval` (NameRTS), concurrent changes (Uber) | the scheduled full run catches them after the fact |

## 4. testmon, tried first (ADDENDUM 01 item 3)

### 4.1 What its code shows

pytest-testmon 2.3.1, installed into `/tmp/sel169/tm` (a venv with `--system-site-packages`, outside the repository).
`TestmonCollector.setup_coverage(self, subprocess=False)` calls `setup_subprocess` only when `subprocess` is true. That
method writes a coverage rc file and sets `COVERAGE_PROCESS_START`. No caller passes `subprocess=True`. The two calls
are `self.setup_coverage()` (`testmon_core.py` line 655) and the definition itself. The package's metadata does not
mention subprocesses at all. So the 2.3.1 that SEL-041 measured never measures a child process. The `--testmon-
singleprocess` option ("Don't track subprocesses") exists, but tracking is not wired. Even if it were, the child data
files are written with `parallel = True` and no test context, and nothing in testmon reads them back.

### 4.2 Measured again on today's suite

The map was built once on this branch's suite, in a shared clone under `/tmp`: `pytest tests/ --testmon -n 3`, 5,037
s (1:23:56) beside the recorder's run, 5,495 passed, 6 failed, a 4.5 MB `.testmondata`. The six failures are tests
that read where the checkout sits (`test_sel063_part_b`'s three, `test_sel114_promotion`, `test_go`, `test_qc_chart`),
and they fail the same way in every clone this task made. Then each of the 25 seeds (section 6) was edited into the
clone alone, and testmon was asked what it would run (`--testmon-nocollect --collect-only`).

- Where a test executes the changed function in its own process, testmon selects it.
- **Where a test reaches the changed function only through a child process, testmon misses it.** For the three
  `git` hook seeds (S13 to S15), the copied gate plugin (S25) and one script run as a child (S20), testmon selects
  nothing beyond the 4 files that failed in its build; it always re-runs failing tests. For S18 (`mcp-call` in a
  child) and S01 it selects 1 of 19 and 1 of 20 failing files. In all it caught 13 of 22 seeds and missed 304 failing
  test files. That is SEL-041's 39-of-41 result again, on today's suite, and section 4.1 is its cause.

testmon fails on this suite, as ADDENDUM 01 asks to be said exactly: it records only the pytest process, and seldon's
dispatcher, hooks, stations and MCP tools are tested through child and grandchild processes. So a recorder was
written (section 5). Per-seed numbers are in section 6 and `docs/evidence/sel163/testmon.md`.

## 5. The recorder, and what each test file reaches (step 2)

**Method** (`docs/evidence/sel163/tools/reach_run.py`). This is Ekstazi's method as FAC-312 applied it: record by
running the tests, with each test file as one unit. It is finer than a file in one respect, for NameRTS's reason.
seldon's `tests/conftest.py` imports `seldon.cli`, so every test file imports every module (SEL-041 evidence 3). A
record of files executed would say every test depends on everything.

- Each test file runs as its own `pytest <file>` process, without xdist. Every process it starts belongs to it: a
  `git commit` and its hooks, a dispatcher pass, a stub session, an `mcp-call`.
- coverage.py measures that process and every Python descendant. `COVERAGE_PROCESS_START` names an rc file with
  `parallel = True` and `patch = subprocess, _exit, execv`. FAC-312's `sitecustomize` hook, loaded from `PYTHONPATH`,
  gives the variable back to children that are started with an explicit environment.
- Each executed line is mapped to the innermost function whose body holds it. A line outside every function body is
  the module's import-time block, `<module>`.
- The same hook records the repository files the process tree opens or passes to a child, and the directories it
  lists. A stat is not counted as a read. The first table counted stats, and every test then "read" `README.md`
  (`tools/reads_rebuild.py` says why).
- It is checkpointed per unit, as CLAUDE.md section 15 requires. A SIGKILL of the driver part-way through, followed
  by a restart, gives the same rows and runs no finished unit again (`data/check_resume.txt`). That test found one
  defect, which was fixed before the full run: a killed driver left its unit's pytest running.

**The run** (`reaches.md`). It recorded 321 of 321 test files, with no unit timed out and no recorder error. It took
26,017 unit-seconds: about 90 minutes of wall time at 5 workers, beside testmon's build. The whole gate is 2,760 s at
`-n 6`. It measured 11,626 Python processes, a median of 4 per test file and a maximum of 651. Coverage's overhead on
the smoke unit was about 1.0x.

- **The reach is narrow below the import line.** 2,827 functions were executed by some test. The median function is
  executed by 5 of 321 test files. The import-time block of the median module runs in 88 test files. 55 functions run
  in more than half the test files. They are the conftest fixtures, the test database helpers, and the event store's
  append path.
- **51 test files run the primary checkout's seldon in some child process**, not the tree under test. Those children
  were started without the tree on `PYTHONPATH`, so they imported the installed (editable) seldon. In the gate, such a
  child tests main's code, not the branch's. SEL-147 fixed the gate command's own entry. These children drop it.
  This is a finding about the gate, separate from selection. It is listed as an open item in the RESULT.
- **Row format 2** (after the seeds; section 6): code a test runs from a copy is mapped back to the file it copies.
  That covers a copy of the package under `tmp_path`, and the gate's plugin, which is copied to a scratch directory as
  `seldon_gate_recorder.py`. The table was recorded again at row format 2: 321 of 321 test files, no unit timed out, no recorder error, 2,839 functions, median 5 test files per function. The replay and the seed judging in section 6 use it.

## 6. Replay and seeds (steps 3 and 4)

### 6.1 Seeds (step 4; `docs/evidence/sel163/seeds.md`)

25 seeds were chosen without looking at the table (`tools/seeds.yaml` says how each was chosen):

- 12 functions called in the pytest process;
- the three `git` hooks;
- the Stop and PreToolUse hooks, and `mcp-call`;
- two scripts run as children, and two test helpers;
- two `gate_plan` constants;
- the gate plugin that is copied before it runs.

Each one raises when a switch file exists. The whole suite ran with the seeds on, and each failing file was assigned
to a seed by the failure text, or by re-running the file with that seed alone on. 22 seeds broke at least one test
file. 3 broke none (S19, S23, S24) and say nothing either way.

| selection | seeds caught (of 22) | failing test files missed |
|---|---|---|
| the table, row format 1 | 20 | 7 (S01: 1, a package copied under `tmp_path`; S25: 6, the copied plugin) |
| **the table, row format 2** (copies mapped back) | **22** | **0** |
| pytest-testmon 2.3.1 | 13 | 304 (all reached through a child process, but one file under S04 and S21) |

So the record meets R30's condition on the seeds: every seeded change selected every test it broke, under the suite's
own xdist and subprocess use. Row format 1's two misses were a class of miss, code run from a copy. The fix is a named
list that a new copy has to join, so it belongs in (d) below and not only in this run's data.

### 6.2 Replay (step 3; `docs/evidence/sel163/replay.md`)

The replay covers main's fast-forward merges since 2026-11-29T13:00: 106 merges, 85 of which change a `.py` file.
Each one is planned against the row format 2 table. Seconds are test-seconds from the gate's last whole-suite junit:
16,013 test-seconds over 321 files, 2,760 s of wall time at `-n 6`.

| reading | plans full | median share of test-seconds | more than half | 10% or less | mean share |
|---|---|---|---|---|---|
| A: functions; non-code by today's slices | 29 | 0.95 | 71 | 11 | 0.81 |
| B: A plus measured reads | 6 | 0.90 | 68 | 13 | 0.76 |
| C: B plus names for module-level lines | 6 | 0.78 | 58 | 15 | 0.65 |

- **The median change selects more than half the suite under every reading.** The best reading, C, selects 78% of
  the test-seconds, and 58 of 85 changes select more than half. This is the task's second stop condition. Part B
  stops here.
- **The shared modules.** Of the 79 changes C does not make full, 52 select more than half. In 44 of those 52, one
  changed function selects more than half on its own. They are the dispatcher pass and what it calls:
  - `core/dispatch.py`: `load_dispatch_config` (0.90 of test-seconds), `evaluate`, `static_checks`, `disk_state`;
  - `commands/dispatch.py`: `dispatch_once`, `evaluate_queue`, `_gate_reading`, `_reconcile`, `_held`;
  - `commands/dispatch_worktree.py`: `_merge`, `finish_session`;
  - `core/stations.py`: `load_stations_config` (0.87), `inspect`;
  - `core/events.py`: `append_events` (0.91);
  - `core/reconcile.py:classify` and `core/controls.py:try_limits`.

  Most test files of the dispatcher, the stations and the hooks drive a whole pass through a scaffold. So any change
  to the pass reaches most of the suite. The selection is right to choose them: the seeds in these functions (S04: 68
  failing files) break that many tests.
- **The full plans left under B and C** come from `pyproject.toml` (3 changes), the gate configuration (2) and
  `tests/conftest.py` (1). Measured reads removed the other 23 of reading A's 29, which were paths no slice names.
- Over the week, reading C would have run 65% of the test time that whole-suite gates ran. The 15 smallest plans ran
  10% or less.

## 7. The five questions (ADDENDUM 01 item 4)

**(a) How the selection is computed.** By the method of Ekstazi and NameRTS, at the grain section 5 measured:

- A record of what each test file executes: the functions, in every Python process it starts, and the repository
  files its process tree reads. It is built by running the tests (section 5).
- A change's lines come from `git diff` against the merge base. Each changed line inside a function selects the test
  files that executed that function. Blank and comment lines select nothing.
- A changed line outside every function selects by the names its statement binds: the functions, in the same file or
  in a file that imports it, that load the name (NameRTS's global nodes). A statement with an import-time side
  effect (a bare call, a `__future__` import) selects every test file that ran the module's import block. Any change
  at module level also runs the cheapest test file that imports the module, so an import that breaks is seen.
- A changed path that is not code selects by AD-034's declared slices, then by the measured reads.
- R31 stays: changed test files, test files the record does not hold yet (new tests), and the tests that failed
  last time.

**(b) What forces everything, and how that set is kept small.** The changes the record cannot reason about, which
is Yoo and Harman's controlled-regression assumption made concrete. In this replay that was:

- `pyproject.toml` (the environment; 3 changes);
- `tests/conftest.py` (1);
- the gate configuration in `seldon.yaml` (2).

That is R32's set today, minus "any path no slice names". Measured reads replace that clause, and it was the cause of
23 of the 29 full plans under reading A. Two more belong in the set: the recorder and its configuration, since a
changed recorder makes the table stale; and a table older than the code it describes (see (e)). The set stays
small because each item is named, and a new kind of input that no item covers becomes a forced path only when a
seed shows a miss.

**(c) Where and how often everything runs.** Where it runs now, with no change: R38's scheduled whole suite on main
and R39's closure on red. The field runs everything after merge in batches (TAP's milestones, about every 45
minutes; Elbaum's post-submit) or at a set period (Microsoft). The record can be rebuilt in that same scheduled run,
so it costs no second run (see (e)). The trade the replay shows is the operator's. Selection alone saves about a
third of test time at merge. More than that needs one of two things. One is a merge-time budget that runs the
selected tests most likely to fail and leaves the rest to the scheduled run (Elbaum). That finds some failures after
merge, which R39 then closes on. The other is splitting the dispatcher-pass tests so that fewer of them run a whole
pass. That is waiting time against how late a failure is found, a value input this note does not decide.

**(d) Known misses, and what covers each.**

| miss | seen here | what covers it |
|---|---|---|
| a child process that runs the primary checkout's seldon, not the tree under test | 51 test files (section 5) | fix the gate (the child must import the tree under test). Until then the record maps those lines to the files they copy. The scheduled run on main covers main. |
| code a test reads as text (`inspect.getsource`), not runs | 10 test files; the recorder does not count `.py` reads | count `.py` reads as reads, or force those test files when the read module changes |
| code run from a copy (a package copied under `tmp_path`, the gate plugin copied as `seldon_gate_recorder.py`) | S01 and S25 missed at row format 1 | row format 2's `copies` map, a named list that a new copy must join |
| test order and shared state (Zhang 2014, Bell 2015, Gyori 2015) | the 4 location-dependent files failed in every clone | the scheduled whole suite on main (R38) |
| flaky tests (Luo 2014) | none in the seeded runs; a file that failed in a whole run and passed alone would have been set aside, not counted | R38 |
| `exec`/`eval` of built strings, and calls back from library code (NameRTS's two unsafe commits) | not seen | R38 |
| concurrent changes merged one after another (Ananthanarayanan 2019) | not measured | R38 and R39 |

**(e) The cost of keeping the record current.** One whole record was 26,017 unit-seconds, about 90 minutes of wall
time at 5 workers. The gate's whole suite is 16,013 test-seconds, 46 minutes at `-n 6`. So recording costs about 1.6
times the test time of a whole run. It costs that because each test file runs in its own process under coverage, not
because coverage's per-line cost is high (1.0x on the smoke unit). The table is about 300 KB compressed. Ekstazi
keeps the record current by re-recording the tests it runs. Here that would mean recording each selected test file
in the merge gate, which is one pytest process per file and slower than xdist's shared workers. The other way is a
whole re-record in R38's scheduled run. Between rebuilds, a change can add a call that the table does not have yet.
That call sits inside the changed function, and the tests that executed the old version of that function are
selected. So the gap is the dynamic-selection argument Gligoric proves safe, as long as every merge re-records what
it changed.

## 8. How a consumer would switch it on, and where the whole suite still runs

Nothing here was built. AD-034-R30 already reserves `dispatch.gate.coverage_map`. It accepts only `none` until an
arm passes seeded changes "under the project's own xdist and subprocess use". On seldon's suite this arm passed the
seeds but failed the task's median stop condition. If a design rules to build it, a consumer would switch it on by:

1. giving its `seldon.yaml` a `dispatch.gate.coverage_map` that names the recorder's table, and the `copies` its
   tests make of its own code (an empty list when it copies none);
2. letting the scheduled full run (R38) build the table, so that no consumer pays for a second whole run;
3. running the seed check of section 6 once on its own suite before the value is accepted, as R30 requires.

A consumer that keeps `none` keeps today's plans: slices, R31, and everything for code. The consumers differ, so
none inherits seldon's verdict:

- factory already records reads at run time (FAC-312) for its data files;
- hazbrief (factory DN-011) keeps `src` full for NameRTS's eager-import reason;
- squiddy's and critical-thinking-ai's suites were not measured here.

Wherever it is switched on, the whole suite still runs on main on R38's schedule. R32's forced set, (b) above, still
runs everything at merge.

## 9. What must be fetched (this task had no network)

Nothing was fetched, except pip's download of `pytest_testmon-2.3.1-py3-none-any.whl` from `pypi.org`, which ADDENDUM
01 item 3 asks for. To read the leads above, a task needs these hosts:

- `learn.microsoft.com` (`/vsts/build-release/test/test-impact-analysis`) and `devblogs.microsoft.com`
  (`/devops/accelerated-continuous-testing-with-test-impact-analysis-part-3/`): Microsoft's Test Impact Analysis.
- `docs.datadoghq.com` (`/tests/test_impact_analysis/`): Datadog's Test Impact Analysis.
- `testing.googleblog.com` (`/2011/06/testing-at-speed-and-scale-of-google.html`), `hackthology.com`
  (`/pdfs/icst-2025.pdf`), `bazel.googlesource.com` (`/bazel/+/refs/heads/release-9.3.0/scripts/ci/ci.sh`).
- `martinfowler.com` (`/articles/rise-test-impact-analysis.html`).
- `arxiv.org` (`/pdf/1810.05286.pdf`, Meta's predictive test selection).
- `coverage.readthedocs.io` (`/en/latest/subprocess.html`) and `testmon.org` (`/blog/determining-affected-tests/`),
  to re-read under this note's own receipts what squiddy DN-061 read on 2026-11-15.
