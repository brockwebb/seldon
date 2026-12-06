# SEL-169 Part A step 3: seldon's merged code changes of the last 7 days, replayed against the reach table

`tools/replay.py` (method in its docstring) over main's reflog fast-forwards since 2026-11-29T13:00: 106 merges, 85 of which change a `.py` file. Seconds are test-seconds from one whole-suite junit (`full.junit.xml...`, 5503 tests, 16013 test-seconds over 321 files, 2760 s wall at `-n 6`). A plan's wall time is roughly its share times that wall time (SEL-055 checked that estimate against two measured scoped gates).

Three readings:

- **A, functions; non-code by today's slices.** A changed line selects the test files that executed the function it is in. A line outside every function selects every test file that ran the module's import-time block (in seldon, nearly all: conftest imports the CLI). A non-code path no slice names makes the plan full (R32 as it stands).
- **B, A plus measured reads.** A non-code path no slice names selects the test files whose process trees read it.
- **C, B plus names.** A module-level line selects by the names its statement binds: the functions, in the same file or in a file importing it, that load the name (NameRTS's global-variable nodes). An import-time side effect (a bare call, a `__future__` import) still selects every importer; every module-level change also runs the cheapest test file that imports the module.

| reading | plans full | median share of test-seconds | 25th to 75th | max | more than half | 10% or less | median share of test files |
|---|---|---|---|---|---|---|---|
| A | 29 | 0.95 | 0.83 to 1.00 | 1.00 | 71 | 11 | 0.66 |
| B | 6 | 0.90 | 0.77 to 0.97 | 1.00 | 68 | 13 | 0.53 |
| C | 6 | 0.78 | 0.24 to 0.94 | 1.00 | 58 | 15 | 0.34 |

**The median code change still selects more than half the suite under every reading** (C: 78% of test-seconds, 58 of 85 changes over half). That is the task's second stop condition.

## Why: the shared functions

Of the 79 code changes C does not make full, 52 select more than half the test-seconds. In 44 of those, at least one changed function selects more than half on its own. The functions that do it most often (`tools/replay_diag.py`):

| changes it carried past half | its own share of test-seconds | function |
|---|---|---|
| 7 | 0.899 | `seldon/core/dispatch.py:load_dispatch_config` |
| 7 | 0.6 | `seldon/commands/dispatch_worktree.py:_merge` |
| 6 | 0.652 | `seldon/commands/dispatch_worktree.py:finish_session` |
| 6 | 0.706 | `seldon/core/dispatch.py:evaluate` |
| 5 | 0.674 | `seldon/commands/dispatch.py:_gate_reading` |
| 4 | 0.703 | `seldon/commands/dispatch.py:evaluate_queue` |
| 4 | 0.702 | `seldon/commands/dispatch.py:dispatch_once` |
| 4 | 0.759 | `seldon/core/dispatch.py:static_checks` |
| 3 | 0.728 | `seldon/core/reconcile.py:classify` |
| 3 | 0.699 | `seldon/commands/dispatch.py:_reconcile` |
| 3 | 0.869 | `seldon/core/stations.py:load_stations_config` |
| 3 | 0.726 | `seldon/core/controls.py:try_limits` |
| 3 | 0.729 | `seldon/core/stations.py:inspect` |
| 3 | 0.909 | `seldon/core/events.py:append_events` |
| 3 | 0.701 | `seldon/commands/dispatch.py:_held` |
| 3 | 0.693 | `seldon/core/dispatch.py:disk_state` |
| 3 | 0.868 | `seldon/core/verdict_work.py:load_settings` |
| 3 | 0.708 | `seldon/commands/dispatch.py:_verdict_work` |
| 3 | 0.702 | `seldon/commands/dispatch.py:_pass` |
| 3 | 0.739 | `seldon/commands/dispatch.py:_session_settings` |

They are the dispatcher's own pass: its configuration loader, its queue evaluation, the merge and finish of a session, the event append. seldon's heaviest test files (`test_dispatch_launch`, `test_dispatch_parallel`, `test_sel054_identity_and_controls`, `test_sel024_gate_record`) run whole dispatcher passes, and most seldon tasks change that pass. A test-file record cannot separate them; whether a per-test record could is not measured here.

## What made plans full

- A: unmatched 25, gate_config_changed 2, full_path 1, conftest 1.
- C: full_path 3, gate_config_changed 2, conftest 1.
- Non-code paths no slice names that no test read (B and C select nothing for them): none: every one was read by some test.
- `.py` files changed that no test executed (select nothing by themselves): 73 changes to 72 files, e.g. `docs/evidence/sel091/data.py`, `docs/evidence/sel079/analyze.py`, `docs/evidence/sel079/commit_cost.py`, `docs/evidence/sel079/durations.py`, `docs/evidence/sel079/mkcopy.py`, `docs/evidence/sel079/runner.py`.

## Every code change

| merged | branch | subject | paths | A | B | C | C files |
|---|---|---|---|---|---|---|---|
| 2026-11-29T13:10 | `zany-zooming-fiddle` | result: SEL-069 builds AD-038-R50; the reconciler commits a quiet untr | 8 | full | 0.84 | 0.85 | 136 |
| 2026-11-29T15:27 | `streamed-discovering-castle` | result: SEL-070 Part B's spend reading | 30 | full | 0.97 | 0.97 | 247 |
| 2026-11-29T16:52 | `twinkling-swimming-comet` | result: SEL-071 Part B's spend reading | 27 | full | full | full | 321 |
| 2026-11-29T20:28 | `buzzing-meandering-jellyfish` | result: REVIEW-003 round two, kept branch replayed onto 94789f8d and t | 9 | 0.30 | 0.30 | 0.30 | 45 |
| 2026-11-29T22:23 | `snappy-swinging-bonbon` | result: SEL-072, REVIEW-003 F-01, F-02, F-09, F-11, F-12, F-14, F-15,  | 22 | full | 0.97 | 0.97 | 263 |
| 2026-11-30T00:53 | `bright-prancing-quokka` | result: SEL-073, REVIEW-003 F-03, F-04, F-06, F-07, F-08, F-10, F-16,  | 9 | full | 0.90 | 0.84 | 127 |
| 2026-11-30T14:38 | `parsed-frolicking-jellyfish` | docs: SEL-078 RESULT completed (acceptance, suite, spend) | 14 | 0.98 | 0.98 | 0.94 | 222 |
| 2026-11-30T18:00 | `resilient-knitting-rose` | result(SEL-077): RESULT and the six REVIEW-004 Issue traces | 18 | full | full | full | 321 |
| 2026-11-30T19:12 | `frolicking-noodling-metcalfe` | result: SEL-074 round three, replayed onto e50dce8 after SEL-078 merge | 21 | full | 1.00 | 0.96 | 237 |
| 2026-11-30T21:02 | `joyful-imagining-tulip` | result: SEL-075 return filed to factory (FAC-143, ea0070c9); filing 19 | 11 | 0.91 | 0.91 | 0.76 | 102 |
| 2026-12-01T01:05 | `silly-booping-graham` | result: SEL-079 RESULT, Part B's spend at its boundary | 24 | 0.94 | 0.94 | 0.94 | 170 |
| 2026-12-01T03:42 | `eventual-splashing-gray` | result: SEL-080 RESULT and the F-01/F-02 Issue-trace events | 4 | 0.86 | 0.86 | 0.74 | 71 |
| 2026-12-01T05:31 | `hashed-sniffing-wall` | result: SEL-083 RESULT, REVIEW-006 F-03 to F-07 and F-09 fixed | 16 | full | 1.00 | 1.00 | 321 |
| 2026-12-01T07:21 | `floating-percolating-lobster` | result(SEL-081): RESULT, and the seven REVIEW-005 Issue traces (F-03.. | 42 | full | full | full | 321 |
| 2026-12-01T10:25 | `wobbly-marinating-liskov` | result: SEL-084 spend line | 28 | 0.28 | 0.28 | 0.28 | 76 |
| 2026-12-01T11:05 | `rosy-dancing-hearth` | result: SEL-082 spend measured at part-complete | 6 | full | 0.85 | 0.84 | 186 |
| 2026-12-01T12:26 | `foamy-sprouting-map` | result: SEL-085 RESULT; F-03/F-04 CHANGES AD-034-R44, seven duplicate  | 7 | 1.00 | 1.00 | 0.88 | 189 |
| 2026-12-01T13:12 | `eventual-popping-kite` | result: SEL-086 RESULT; REVIEW-007 F-01, F-03 to F-07 fixed and traced | 10 | 0.90 | 0.90 | 0.74 | 93 |
| 2026-12-01T14:26 | `inherited-sauteeing-nest` | result: SEL-087 RESULT; REVIEW-007 F-02 fixed and traced to its tests | 4 | 0.86 | 0.86 | 0.74 | 69 |
| 2026-12-01T16:06 | `nested-popping-pond` | result: SEL-088 spend measured by part-complete (311K tokens) | 17 | 0.93 | 0.93 | 0.93 | 172 |
| 2026-12-01T18:57 | `dreamy-petting-ladybug` | SEL-089: RESULT | 10 | full | 0.09 | 0.09 | 29 |
| 2026-12-01T19:39 | `resilient-mixing-pancake` | result: SEL-090, SEL-076 replayed with the result.py conflict resolved | 21 | full | 1.00 | 0.97 | 248 |
| 2026-12-01T22:10 | `cheerful-wishing-starlight` | result: SEL-091, the auto-mode red was an order-dependent test (a left | 3 | full | full | full | 321 |
| 2026-12-01T23:08 | `frolicking-bouncing-snowflake` | result: SEL-092 spend at Part C | 22 | 0.09 | 0.09 | 0.09 | 30 |
| 2026-12-02T00:57 | `resilient-stirring-walrus` | fix: SEL-093 script, drop an unused local (pyflakes) | 14 | full | 0.09 | 0.09 | 30 |
| 2026-12-02T01:50 | `zany-shimmying-dove` | test+result(SEL-094): check-row key set gains the load fields (erratum | 13 | full | 1.00 | 0.95 | 205 |
| 2026-12-02T02:51 | `nested-sleeping-pretzel` | result(SEL-095): RESULT with receipts | 14 | 0.96 | 0.96 | 0.93 | 180 |
| 2026-12-02T05:05 | `refactored-discovering-popcorn` | result(SEL-095): RESULT with the family re-verify, filings and checks | 22 | full | 0.94 | 0.13 | 46 |
| 2026-12-02T08:16 | `breezy-sparking-horizon` | result(SEL-096): spend from the dispatch log's count | 33 | 0.98 | 0.98 | 0.97 | 253 |
| 2026-12-02T09:26 | `typed-bouncing-shore` | result: SEL-102 the gate-command repair (c0e7eb46) picked alone; full  | 3 | full | full | full | 321 |
| 2026-12-02T11:20 | `tingly-frolicking-shell` | result: SEL-097, a precedes edge says its kind and a writes pair is he | 16 | full | 1.00 | 0.96 | 250 |
| 2026-12-02T12:47 | `compressed-percolating-valiant` | result: SEL-098, a project may opt in to optimistic dispatch, decided  | 13 | 0.95 | 0.95 | 0.94 | 198 |
| 2026-12-02T13:46 | `foamy-dreaming-knuth` | record: SEL-100 RESULT spend line | 11 | full | 0.97 | 0.95 | 228 |
| 2026-12-02T17:04 | `pure-mixing-hinton` | record: SEL-101 RESULT spend measured at part-complete | 24 | 0.98 | 0.98 | 0.97 | 248 |
| 2026-12-02T19:56 | `synchronous-wandering-whistle` | record: SEL-103 RESULT spend at part-complete A | 13 | full | 0.77 | 0.09 | 31 |
| 2026-12-02T22:21 | `fancy-plotting-kernighan` | record: SEL-106 RESULT spend at part-complete A | 2 | 0.71 | 0.71 | 0.71 | 74 |
| 2026-12-02T23:20 | `scalable-scribbling-hejlsberg` | result: DIAG-001 records the scoped gate's one red test as order-depen | 18 | 0.09 | 0.09 | 0.09 | 28 |
| 2026-12-03T01:07 | `hidden-mixing-widget` | result: SEL-114 RESULT (releases, promotion, supervisor-lost landing;  | 28 | 0.97 | 0.97 | 0.97 | 213 |
| 2026-12-03T02:05 | `sunny-doodling-hamster` | result: SEL-107 spend from part-complete | 6 | 0.87 | 0.87 | 0.70 | 66 |
| 2026-12-03T02:46 | `jiggly-orbiting-forest` | result: SEL-108 spend from part-complete | 4 | 0.87 | 0.87 | 0.19 | 35 |
| 2026-12-03T03:37 | `typed-questing-sloth` | result: DIAG-002 records the stop gate's refusal on check 3 and that t | 17 | 0.09 | 0.09 | 0.09 | 28 |
| 2026-12-03T05:02 | `zany-swimming-gray` | result: REVIEW-010, 18 findings, 2 data_loss fixes test-first, 2 queue | 12 | 0.93 | 0.93 | 0.93 | 217 |
| 2026-12-03T07:45 | `mutable-wiggling-umbrella` | test: SEL-111 Part A check fits its computed limit; controls read part | 10 | 0.96 | 0.96 | 0.75 | 100 |
| 2026-12-03T09:12 | `vast-doodling-summit` | result: SEL-112, a finished task's worktree is swept whatever its bran | 9 | full | 0.75 | 0.75 | 90 |
| 2026-12-03T10:13 | `drifting-hopping-reef` | result: SEL-113 spend at the Part B boundary | 10 | 0.90 | 0.90 | 0.75 | 102 |
| 2026-12-03T12:14 | `calm-beaming-bubble` | result: SEL-115, the Network header is held at the tool gate and Bash  | 14 | full | 0.90 | 1.00 | 321 |
| 2026-12-03T13:21 | `immutable-noodling-cosmos` | result: SEL-116, a zero Spend gets the floor's ceiling and a launch wi | 7 | full | 0.94 | 0.76 | 87 |
| 2026-12-03T14:35 | `dynamic-gathering-stroustrup` | record: SEL-119 RESULT spend at part-complete A | 4 | 0.05 | 0.05 | 0.05 | 7 |
| 2026-12-03T17:15 | `moonlit-launching-trinket` | record: SEL-120 RESULT spend at part-complete A | 4 | 0.89 | 0.89 | 0.19 | 39 |
| 2026-12-03T19:08 | `typed-exploring-thompson` | record: SEL-118 RESULT spend at part-complete A | 4 | 0.09 | 0.09 | 0.09 | 30 |
| 2026-12-03T19:17 | `compressed-launching-canyon` | record: SEL-122 replays SEL-110 onto main; SEL-110 RESULT with its sui | 10 | 0.96 | 0.96 | 0.92 | 179 |
| 2026-12-03T20:39 | `partitioned-cuddling-pixel` | record: prior-art verify docs/design/AD-036_prior_art_receipts_gate.md | 14 | 0.94 | 0.94 | 0.96 | 218 |
| 2026-12-03T21:48 | `abstract-stargazing-beaver` | record: SEL-124 RESULT spend at Part B | 12 | 0.75 | 0.75 | 0.24 | 57 |
| 2026-12-03T23:08 | `memoized-finding-patterson` | record: SEL-125 Part B evidence and RESULT | 8 | 0.84 | 0.84 | 0.11 | 35 |
| 2026-12-04T00:24 | `glimmering-marinating-oasis` | record: SEL-126 RESULT, full suite green | 6 | 0.75 | 0.75 | 1.00 | 321 |
| 2026-12-04T01:51 | `fuzzy-chasing-donut` | record: SEL-127 RESULT, Part A and the full suite green, AD-037-R27 am | 8 | full | 0.96 | 0.81 | 131 |
| 2026-12-04T03:25 | `precious-cooking-breeze` | record: SEL-128 RESULT, metered spend at Part A's boundary | 10 | 1.00 | 1.00 | 1.00 | 321 |
| 2026-12-04T06:41 | `zippy-watching-whistle` | record: prior-art verify docs/design/AD-036_prior_art_receipts_gate.md | 31 | 0.93 | 0.93 | 0.93 | 188 |
| 2026-12-04T07:33 | `parsed-waddling-kay` | record: SEL-131 RESULT (default name keeps the token; graph holder rea | 4 | 0.83 | 0.83 | 0.05 | 26 |
| 2026-12-04T08:28 | `sprightly-inventing-bumblebee` | record: SEL-132 RESULT and evidence (full suite green; four held tasks | 7 | 0.92 | 0.92 | 0.67 | 83 |
| 2026-12-04T09:33 | `squishy-enchanting-stallman` | record: SEL-133 RESULT (plan_item_taken built; plan items stay the pla | 8 | 0.83 | 0.83 | 0.94 | 192 |
| 2026-12-04T11:07 | `smooth-conjuring-brook` | record: SEL-134 RESULT, the returns (factory FAC-263 filed; squiddy re | 4 | 0.94 | 0.94 | 0.16 | 31 |
| 2026-12-04T13:16 | `modular-percolating-hartmanis` | record: SEL-135 RESULT (one landed predicate, total egress audit, merg | 9 | 0.95 | 0.95 | 0.79 | 110 |
| 2026-12-04T17:41 | `squishy-humming-wigderson` | record: SEL-137 RESULT names its return, factory FAC-264 | 5 | 0.90 | 0.90 | 0.74 | 88 |
| 2026-12-04T19:20 | `generic-tickling-matsumoto` | record: SEL-138 RESULT names Issue ab097bf5 (SEL-133's re-registration | 5 | 0.83 | 0.83 | 0.27 | 73 |
| 2026-12-05T00:59 | `dreamy-forging-mccarthy` | record: SEL-140 RESULT, above_band refused at registration and alarmed | 18 | 1.00 | 1.00 | 0.94 | 186 |
| 2026-12-05T02:58 | `compiled-discovering-shore` | result(SEL-061): tokens per Part | 20 | full | 0.38 | 0.38 | 93 |
| 2026-12-05T04:49 | `snappy-crafting-meerkat` | result(SEL-141): RESULT; R39 reads finish_landed, 6 red on base, ADDEN | 5 | 0.90 | 0.90 | 0.75 | 93 |
| 2026-12-05T07:13 | `sharded-booping-grove` | result(SEL-142): RESULT; finished work first under declared (ADDENDUM  | 19 | full | 1.00 | 0.89 | 213 |
| 2026-12-05T09:07 | `dapper-enchanting-snowflake` | result(SEL-143): RESULT; merge commit refused at the finish (AD-037-R3 | 11 | 0.96 | 0.96 | 0.23 | 54 |
| 2026-12-05T11:24 | `jiggly-dreaming-sketch` | result(SEL-144): RESULT; the merge round's gate_record pass takes the  | 12 | 0.96 | 0.96 | 0.91 | 155 |
| 2026-12-05T13:15 | `cheerful-popping-pizza` | result(SEL-146): RESULT; check_needs_shell in every project, tilde/com | 9 | 0.96 | 0.96 | 0.78 | 127 |
| 2026-12-05T15:21 | `fancy-baking-galaxy` | result(SEL-149): spend line from the part_complete records | 10 | 0.83 | 0.83 | 0.84 | 138 |
| 2026-12-05T19:12 | `partitioned-dreaming-jellyfish` | result(SEL-147): spend line from the part_complete record | 8 | full | full | full | 321 |
| 2026-12-05T22:26 | `functional-floating-knuth` | result(SEL-154): spend line from the part_complete record | 13 | 0.09 | 0.09 | 0.09 | 29 |
| 2026-12-05T23:47 | `tranquil-prancing-acorn` | record: SEL-136 RESULT (redrive; the Network header holds the MCP reso | 8 | full | 0.89 | 0.92 | 171 |
| 2026-12-06T01:04 | `composed-booping-origami` | result(SEL-150): spend line from the part_complete record | 3 | 0.02 | 0.02 | 0.02 | 6 |
| 2026-12-06T01:45 | `frolicking-inventing-mist` | result(SEL-151): spend line from the part_complete record | 2 | 0.02 | 0.02 | 0.02 | 5 |
| 2026-12-06T03:06 | `prancy-marinating-thimble` | result(SEL-153): spend line from the part_complete record | 3 | 0.77 | 0.77 | 0.77 | 96 |
| 2026-12-06T07:08 | `delightful-percolating-cray` | result(SEL-145): spend line from the part_complete record | 5 | 0.90 | 0.90 | 0.74 | 87 |
| 2026-12-06T07:58 | `melodic-launching-fairy` | result(SEL-156): spend line from the part_complete record | 3 | 0.09 | 0.09 | 0.09 | 29 |
| 2026-12-06T10:27 | `inherited-zooming-yao` | result(SEL-148): spend line from the part_complete record | 4 | 0.26 | 0.26 | 0.26 | 69 |
| 2026-12-06T10:42 | `twinkly-wondering-peach` | result(SEL-157R): spend line from the part_complete record | 35 | 0.09 | 0.09 | 0.09 | 28 |
| 2026-12-06T12:38 | `foamy-orbiting-map` | result(SEL-158): RESULT, suite record, and the seventh test that pinne | 23 | full | 0.96 | 0.92 | 166 |
| 2026-12-06T13:05 | `velvety-tumbling-haven` | result(SEL-152): spend line from the part_complete record | 8 | 0.09 | 0.09 | 0.09 | 28 |
