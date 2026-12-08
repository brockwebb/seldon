# SEL-189 reading: where hazbrief-mcp's test time goes

Reader's note, 2026-12-08. Read-only: no test was run and nothing in `/Users/brock/GitHub/hazbrief-mcp` was
changed. Sources were read at the working tree (HEAD `b0c6a0b8`, no commit after the 2026-12-04 gate; 201 test files).

## Inputs and method

- **Seconds**: the two JUnit files of the newest scheduled whole-suite gate,
  `logs/dispatch/scheduled.gate.20261204T061627Z-dfc78e23.p45225.junit.xml` (parallel step, `-n auto
  --maxprocesses 6 --dist loadfile`, 8,693 tests, 13,056 s) and `...p59269.junit.xml` (load_sensitive step, 96
  tests, 1,295 s). 8,789 tests, 14,351 test-seconds, as `data/hazbrief-mcp_junit_profile.json` says.
- **Prior art in the repository itself**: hazbrief already measured this once. `docs/evidence/hb223/README.md`
  (HB-223, 2026-11-24) traced every `orchestrator.assemble` call in a gate and found that repeated replays of
  the same committed brief held 51.0 % of summed test seconds; it built `tests/replay_once.py`, a run-shared
  store (pytest-xdist's "execute session fixtures once" pattern, `fcntl` lock, pickle), and cut the parallel
  step from 37:13 to 22:35. Its "Kept fresh" list and item 13 name the same residue this reading finds. This
  reading starts from there rather than re-deriving it.
- **Scripts** (`docs/evidence/sel189/tools/readers/`, copied from /tmp/sel189/): `hb_junit.py` (per-file, per-test seconds), `hb_reach.py` /
  `hb_reach2.py` (AST walk of every test function through module helpers and helpers imported from other test
  modules, to the heavy calls it reaches; one primary kind per test by the priority live > chrome > fresh >
  subprocess > threat > rederive > store), `hb_store.py` (store charges per brief), `hb_class.py` (Job 2),
  `hb_regex.py` (Job 1 regexes, now and at earlier commits).

### What the conftest sets up (tests/conftest.py)

| Fixture / hook | Lines | What it does | Cost |
|---|---|---|---|
| `_isolated_seldon_models_home` | 23-58 | session, autouse: a temporary copy of seldon's model registry and lock | negligible |
| `_replay_census_key` | 66-92 | session, autouse: a placeholder Census key under replay | negligible |
| `_isolated_spend_ledger` | 95-103 | function, autouse: a temporary spend ledger env var | negligible |
| `pytest_configure` | 112-128 | materializes iCloud-evicted held originals before collection | per run |
| `pytest_sessionstart` | 131-153 | renders `docs/evidence/acquisition/queue.html` once on the controller | per run |
| `pytest_ignore_collect` | 169-181 | in the load_sensitive step, skips collecting modules that never name `pytest.mark.load_sensitive` | saves collection |
| `_replay_once_store` | 184-199 | session, autouse: points `tests/replay_once.STORE` at the run's shared base temp dir | none itself; enables the store |

The store (`tests/replay_once.py`) holds two keys per committed brief: `R.replayed(sid)` (brief and event
stream, `on_event` given) and `R.brief(sid)` (no sink), each `cli.replay_brief` of `docs/briefs/<sid>/scenario.json`
at `fixture_now` over the three seed stores (`cli.py:84-125`). 29 committed briefs, so up to 58 full replays
per run, each computed once by whichever worker locks first; every other caller on any worker blocks on the
lock, then unpickles a 2.5-10.4 MB copy (0.01-0.17 s, HB-223 Part B).

## Job 1: what the costliest 20 files build before they assert

"Store" means the run-shared replay above; "fresh assembly" is a test's own `orchestrator.assemble` /
`cli.replay_brief` / `cli.main --replay` (a full replay of the evidence store through every channel, derivation
and render); "live run" is `web.BriefRun(sid, start)` (`web.py:156-449`) whose `start` is a fresh `assemble`,
served through a Starlette `TestClient`.

| # | File | Tests | s | What it builds | Where the seconds sit (JUnit) |
|---:|---|---:|---:|---|---|
| 1 | test_hb131_panels.py | 143 | 1,839 | store (`R.replayed`, `_replayed` :90-93); a fresh live run per `_client()` (:141-155) for every /ask, /record, /page test; a fresh patched replay (:237); SIGKILL/resume subprocesses (:949-969); `model_author.of_brief` view cached per sid (:96-99) | 626 s in the first 29-param test (store charge, mostly lock waits shared with hb141/hb158); 1,203 s in 14 single tests each over 1-3 fresh live runs of csx-day (46-254 s each); 85 tests < 0.1 s |
| 2 | test_hb141_checklist.py | 191 | 1,413 | store (`R.replayed` :56-59); fresh live runs via `_run`/`_start` (:66-78, 155-157); fresh patched replay (:237); Chrome over committed pages (2 tests) | 698 s in the first 29-param test (store charge); 146 s in `render.page_parts` recomputed per test (:556); 551 s in 6 live-run tests (66-137 s each) |
| 3 | test_hb158_less_at_once.py | 162 | 918 | store (`R.replayed`); live run (`_client` :407-410); headless Chrome over a live run (`_probe` @cache :632-640, 3 distinct probes) | 696 s in the 29-param `layers.build` test (store charge); 67 s one /sources live run; 145 s in 3 Chrome probes (~48 s each, the rest of the probe tests read the cache at 0.0 s) |
| 4 | test_hb155_siting.py | 47 | 706 | module @cache `_brief(sid)` = a fresh live run per sid (:45-56), not the store; a fresh live run per test via `_run`/`_finished` (:621-638); Chrome once; packs builder re-derive (:167) | 231 s in the 3-param pair test (one live run per sid, charged to its first test); 410 s in 7 single tests each over 1-2 fresh live runs of csx-day (37-87 s); 29 tests < 0.1 s on seeded geometry |
| 5 | test_hb189_night_clock.py | 238 | 651 | store (`R.brief` :90-93) over 13 dense briefs; `threat.build` recomputed per test (:197, :351ff) | 436 s in the first 13-param test (store charge); 189 s in two tests that each call `threat.build` per brief; 133 tests < 0.1 s |
| 6 | test_hb154_shell.py | 139 | 632 | live run (`_start`, `_client`); headless Chrome via `dump_live` (:158) over a live run; store | 13 load_sensitive Chrome tests 47-74 s each (~602 s); routes 67-70 s each; 29-param page reads 0.0-4.9 s |
| 7 | test_hb132_load_read.py | 134 | 600 | store (`R.replayed`); fresh replay (:382) and fresh seeded `assemble` (:395) | 415 s in the first 29-param test (store charge); 150 s in two fresh-run tests; 17 rule tests on seeded text at 0.0 s |
| 8 | test_brief.py | 37 | 572 | `cli.main --replay` per committed brief into tmp_path (:30-51): the golden master | 572 s in 29 params, 4-114 s each (one full fresh replay each); 8 other tests 0.4 s total |
| 9 | test_hb130_event_stream.py | 78 | 570 | two fresh replays compared (:121); fresh patched replays (:216, :240); live runs for the SSE routes; store | 6 single tests hold 506 s (54-156 s each); 29-param fragment and cue tests ~0.8 s each |
| 10 | test_hb172_stable_layer_rerecord.py | 154 | 517 | each held SCICHEM record re-derived from its response (`SC.derive`, scichem.py:1378), git history (`_git_base_held`) | 474 s in 73 params, one record each (median 2.4 s, max 52 s): genuine compute per item; 37 s one git-history test |
| 11 | test_brief_footprint_citation.py | 59 | 470 | store (`R.brief` :42-45); `cli.write_outputs` renders and writes the appendix to tmp_path in every test (:83, :100) | both 29-param tests carry store charges (HB-223: this module computes no replay, it waits); median 1.4-3.0 s per test is the per-test write |
| 12 | test_brief_dense_gas_layer.py | 41 | 306 | store; 29 fresh patched builds in one test (`_without_cps` :443ff); live SLAB engine runs (`_live` :295-300, `HAZBRIEF_SLAB_RECORD=1`) | 237 s in one test (29 patched fresh builds); 44 s in 2 live engine runs |
| 13 | test_hb173_two_engines.py | 104 | 284 | store (`R.brief`); `threat.build` + `threat.page_html` per test | 251 s in one 5-param test; 99 tests < 1 s |
| 14 | test_build_ics_201.py | 342 | 279 | the ICS 201 MCP tool's own assembly (`build_ics_201`, in-memory FastMCP client), form cached per scenario | spread: 22-param receipt test 3.5 s each; 3 detailed-form tests 12-34 s; 229 tests < 0.1 s |
| 15 | test_evidence_replay.py | 6 | 243 | real-tree seed store: every exchange record jsonschema-validated (:49), every seed record replayed (:87), the seed copied twice and migrated (:122) | 4 tests 17-132 s: a data pass over the whole seed |
| 16 | test_brief_derive.py | 133 | 193 | fresh patched `_brief` builds (stated wind pinned), recorded EPQS/fallback computations | 15 tests 7-41 s; 63-cell key table 0.01 s each |
| 17 | test_hb194_serial_step.py | 10 | 192 | collects the whole suite in two `pytest --collect-only` subprocesses (:75); reach scan of test sources (:134) | 180 s in one test, 13 s in another |
| 18 | test_hb171_threat_timeline.py | 41 | 190 | held quotation blocks read per param; `threat.page_html`/`msel_csv` re-derived per brief over the store | 18 quote params 2.8 s each; 4 re-derive tests 15-36 s |
| 19 | test_hb192_frames.py | 82 | 187 | one fresh patched assembly of csx night with the mesh decoder refused (`_assembled` :88ff, module cache); frame decode | 120 s in the first test (the assembly), 26 + 18 s in two others |
| 20 | test_hb185_daytime_layer.py | 9 | 186 | evidence tables re-derived byte for byte from held runs; git history protocol checks | 158 s one test, 17 s one git-history test |

Shape inside a file: the parametrized-over-29-briefs pattern charges a module's first test per brief with
the store's compute or its lock wait, and every later test of that brief reads a pickle in 0.0-0.2 s. The
single costly tests are each their own fresh assembly (live run, patched replay, or golden master).

### The store's charge is mostly lock waits

Per brief, the same `R.replayed` key is charged in three or four modules at nearly the same seconds
(csx-point-of-rocks-night: 120, 118, 118 s; i495-wilson-bridge-night: 73, 72, 72 s): one worker computes and
the others block on the same lock at the start of the run (all 29-param modules ask for the briefs in sorted
order). Over all store-primary tests parametrized by brief:

| Key | Seconds charged | Sum of the largest charge per brief (~ one computation each) | Rest (~ lock waits) |
|---|---:|---:|---:|
| `R.replayed` (brief + events) | 2,260 | 709 | 1,551 |
| `R.brief` (no sink) | 1,591 | 666 | 925 |
| both | 3,851 | 1,375 | 2,476 |

The waits are real worker time (a blocked worker runs nothing else of its `loadfile` queue), but they are
not compute; the profile's "test-seconds" double-counts them. The two keys replay every brief twice
(`replay_once.py:72-88`: `on_event` is part of the key because the brief records the stream), and
`test_brief.py` replays all 29 a third time through `cli.main` (572 s) to compare bytes.

### Heavy-fixture kinds across all 201 files

**By function (primary kind, each test counted once; AST reach through helpers):**

| Primary kind | Files | Tests | Seconds | Share of 14,351 s |
|---|---:|---:|---:|---:|
| live run (`web.BriefRun` over a fresh `assemble`) | 8 | 89 | 3,450 | 24.0 % |
| store, `R.replayed` | 7 | 391 | 2,273 | 15.8 % |
| store, `R.brief` | 22 | 591 | 1,688 | 11.8 % |
| fresh assembly (patched replay, golden master, own inputs) | 25 | 436 | 2,421 | 16.9 % |
| engine-record re-derive (`scichem.derive`, frames, tables, migration) | 7 | 94 | 805 | 5.6 % |
| subprocess (kill/resume, collect-only, evidence tools) | 59 | 155 | 734 | 5.1 % |
| `threat.build` per test | 5 | 50 | 564 | 3.9 % |
| Chrome with no live run | 16 | 32 | 182 | 1.3 % |
| none of these | 195 | 6,950 | 2,233 | 15.6 % |

By step: the live-run tests are 64 tests / 2,687 s in the parallel step and 25 / 763 s in the load_sensitive
step (the Chrome tests of hb154, hb155, hb158, hb210 each start a live run before Chrome loads it; JUnit does
not split the run from the browser).

**By file (regex over the source; a file's whole JUnit seconds count when it matches, so shares overlap and
overstate):** these are the regexes for counting in git history.

| Kind | Python regex | Files | Tests | s | Share |
|---|---|---:|---:|---:|---:|
| store replay (HB-223) | `from tests import replay_once\|\breplay_once\.(?:brief\|replayed)\(\|\bR\.(?:brief\|replayed)\(` | 30 | 1,912 | 7,457 | 52.0 % |
| fresh assembly | `\b(?:cli\.)?replay_brief\(\|(?<![\w.])assemble\(\|\borchestrator\.assemble\(\|\bcli\.main\(` | 26 | 2,030 | 8,388 | 58.5 % |
| live page run | `\bBriefRun\(` | 8 | 795 | 6,280 | 43.8 % |
| headless Chrome | `\brun_chrome\(\|\bdump_live\(\|from tests\.one_chrome import\|xdist_group\(\s*["\']chrome["\']` | 18 | 1,196 | 4,645 | 32.4 % |
| server or port | `\bTestClient\(\|xdist_group\(\s*["\']server_or_port["\']\|\bsocket\.socket\(` | 22 | 1,228 | 6,613 | 46.1 % |
| subprocess | `\bsubprocess\.(?:run\|Popen\|check_output\|check_call)\(` | 68 | 1,771 | 5,144 | 35.8 % |
| kill and resume | `\bSIGKILL\b\|\bos\.kill(?:pg)?\(` | 11 | 471 | 2,028 | 14.1 % |
| threat compute | `\bthreat\.build\(` | 5 | 444 | 1,248 | 8.7 % |
| engine record re-derive | `\b(?:SC\|scichem)\.derive\(` | 4 | 206 | 558 | 3.9 % |
| ICS 201 tool assembly | `\bbuild_ics_201\b` | 19 | 894 | 1,235 | 8.6 % |
| parametrized over committed briefs | `parametrize\(\s*["\']sid["\']\s*,\s*(?:_ids\(\)\|BRIEFS\|IDS\|R\.committed_ids\(\))` | 10 | 1,059 | 7,046 | 49.1 % |
| git history read | `["\']git["\']\s*,\s*["\'](?:log\|show\|diff\|rev-list\|ls-tree\|cat-file)["\']` | 3 | 400 | 1,169 | 8.1 % |
| scratch git repository | `["\']git["\']\s*,\s*["\']init["\']` | 0 | 0 | 0 | 0 % |

(In the table `\|` is a markdown escape for `|`; the regexes are written in `docs/evidence/sel189/tools/readers/hb_regex.py` `REGEX`.)

The same regexes at earlier commits (files matching / test files), `git show <sha>:<path>`:

| Kind | 2026-12-04 `b0c6a0b8` | 2026-11-20 `93f0beb8` | 2026-11-01 `bbb57ec0` |
|---|---:|---:|---:|
| store replay | 30/201 | 0/175 | 0/75 |
| fresh assembly | 26/201 | 39/175 | 7/75 |
| live page run | 8/201 | 7/175 | 0/75 |
| headless Chrome | 18/201 | 15/175 | 0/75 |
| server or port | 22/201 | 21/175 | 1/75 |
| subprocess | 68/201 | 60/175 | 24/75 |
| kill and resume | 11/201 | 11/175 | 9/75 |
| threat compute | 5/201 | 5/175 | 0/75 |
| engine record re-derive | 4/201 | 3/175 | 0/75 |
| ICS 201 tool assembly | 19/201 | 18/175 | 12/75 |
| parametrized over committed briefs | 10/201 | 8/175 | 1/75 |
| git history read | 3/201 | 3/175 | 0/75 |
| scratch git repository | 0/201 | 0/175 | 0/75 |

Between 11-01 and 11-20 the whole-brief fixture spread (fresh assembly 7 to 39 files); HB-223 (11-24) moved
30 of those files onto the store, leaving 26 that still assemble themselves.

## Job 2: R1 / R2 / W in the costliest 10 files

Classes: **R1** the rule is already a pure function (named); **R2** the rule sits inside an effectful
function (file:lines); **W** wiring (a route, the stream, Chrome layout, kill/resume, a golden master, an
evidence tool). A test that asserts a property of `assemble`'s output inline, with no named function, is
R2 against `orchestrator.assemble` (orchestrator.py:535-), even when it costs nothing because the store
serves it. A test that only reads a committed page, table or config is R1 by convention ("committed
artifact or config read"): its subject is already a value on disk. Every function holding 5 s or more was read and classed by hand ("read"); the rest by a rule on
the calls in their body ("rule"; spot-checked). Counts are per test function, then per collected test.

**All ten files: R1 116 functions / 975 tests / 4,708 s; R2 38 / 244 / 1,289 s; W 57 / 104 / 2,419 s.**

The R1 seconds are not R1 work: 2,870 of them are the store's charge (compute or lock wait) on the first
test per brief in hb131, hb141, hb158, hb189, hb132; 641 s are hb131's /ask refusal tests, whose rule is
`model_author.check_answer` (model_author.py:296-343) but which each start a fresh live run to reach it;
231 s are hb155's live run per brief; 474 s are hb172's genuine per-record `scichem.derive`; 189 s are
hb189's per-test `threat.build`.

Live-run tests by class (all files): R1 13 tests / 873 s (hb131, hb155); R2 24 / 1,044 s (hb130, hb131,
hb141, hb155); W 48 / 1,433 s (hb130, hb131, hb141, hb154, hb155, hb158); 4 / 101 s outside the ten.

<!-- per-file tables follow -->

#### `tests/test_hb131_panels.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 13 | 41 | 1268.1 |
| R2 | 9 | 93 | 216.9 |
| W | 9 | 9 | 354.2 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 162 | `test_the_panel_is_the_alert_events_minus_the_withdrawn_in_kind_order` | 29 | 626.5 | R1 | `checklist.items` (checklist.py:60) via `panel()`; seconds are the store replay charge | read | store_r |
| 618 | `test_a_tool_or_a_view_the_brief_does_not_have_is_refused` | 1 | 253.9 | R1 | `check_answer`/`_check_view`/`parse_answer` (model_author.py:280-370); three fresh live runs | read | fresh,live,store_r |
| 700 | `test_every_call_is_recorded_and_a_replay_answers_with_no_call` | 1 | 143.1 | R2 | `ModelAuthor.call` record/replay (model_author.py:513-587); three fresh live runs | read | fresh,live |
| 949 | `test_a_killed_recording_resumes_to_the_uninterrupted_output` | 1 | 111.5 | W | SIGKILL and resume in subprocesses (standards s.15 rule 8) | read | subproc |
| 682 | `test_a_view_proposal_is_a_layer_or_an_hour_the_page_has` | 1 | 95.5 | R1 | `_check_view` (model_author.py:345-370); two fresh live runs | read | fresh,live,store_r |
| 604 | `test_an_answer_carrying_a_number_no_record_holds_is_refused` | 1 | 83.9 | R1 | `model_author.check_answer` (model_author.py:296-343); fresh live run | read | fresh,live,store_r |
| 591 | `test_an_answer_citing_a_receipt_outside_the_record_set_is_refused` | 1 | 79.4 | R1 | `model_author.check_answer` (model_author.py:296-343); test drives /ask over a fresh live run | read | fresh,live |
| 323 | `test_the_record_route_opens_each_record_with_the_logs_fields` | 1 | 76.5 | W | /record route; `web.record_json` (web.py:902) is R1 underneath | read | fresh,live,store_r |
| 639 | `test_an_answer_carries_each_sentences_receipt_in_d4_form` | 1 | 72.3 | R1 | `check_answer` + `BriefView.input` (model_author.py:182,296); fresh live run | read | fresh,live,store_r |
| 221 | `test_a_cue_line_a_later_settle_drops_is_withdrawn` | 1 | 63.4 | R2 | `alert_changes` closure in `assemble` (orchestrator.py:733-863); fresh patched replay | read | fresh |
| 333 | `test_a_record_is_served_while_the_run_is_live` | 1 | 63.1 | W | record route against `BriefRun.live` mid-run | read | fresh,live |
| 668 | `test_not_in_this_brief_names_the_tool_that_would_gather_it` | 1 | 56.1 | R1 | `check_answer` (model_author.py:296); fresh live run | read | fresh,live |
| 724 | `test_the_box_is_read_only_by_construction` | 1 | 46.7 | W | the app's POST route set | read | fresh,live |
| 874 | `test_the_twenty_recorded_questions_replay_with_no_call` | 1 | 46.7 | W | evidence tool `record_questions.py --check`; xfail(strict) STALE_CSX_EVIDENCE: 46.7 s spent on an expected failure | read |  |
| 396 | `test_the_report_is_the_ics201_and_its_appendix_from_the_blackboard` | 1 | 9.6 | W | /report route | read | fresh,live,store_r |
| 183 | `test_every_panel_line_carries_its_receipt` | 29 | 3.4 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 267 | `test_the_evidence_log_equals_the_record_set_in_count_and_hashes` | 29 | 3.2 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 200 | `test_a_degraded_label_stays_until_its_section_settles_rendered` | 29 | 2.8 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 280 | `test_a_sampled_footprint_names_each_samples_record` | 1 | 0.5 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 254 | `test_the_withdrawal_names_the_settling_record_in_d4_form` | 1 | 0.4 | R1 | `L.label_for`, `L.label_line` | rule | store_r |
| 800 | `test_the_author_and_the_box_read_one_prompt_file` | 1 | 0.3 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 520 | `test_the_captured_page_drew_the_panels_from_the_stream` | 1 | 0.1 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 362 | `test_the_shell_holds_three_columns_with_the_alerts_panel_first` | 1 | 0.1 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 440 | `test_the_print_view_is_the_report_and_nothing_else` | 1 | 0.1 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 828 | `test_the_author_writes_from_a_transcript_and_a_stray_number_is_not_printed` | 1 | 0.1 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 532 | `test_the_captured_view_proposal_is_applied_and_undone` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 715 | `test_without_a_model_route_the_box_answers_a_structured_error` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 878 | `test_twenty_questions_over_the_two_briefs_and_every_receipt_resolves` | 1 | 0.0 | R1 | `model_author._sha` | rule |  |
| 508 | `test_the_captured_print_view_shows_only_the_ics201` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 820 | `test_the_author_is_off_by_default_and_model_turns_it_on` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 847 | `test_numbers_are_compared_by_value` | 1 | 0.0 | R1 | `model_author.numbers` | rule |  |

#### `tests/test_hb141_checklist.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 10 | 150 | 846.5 |
| R2 | 4 | 32 | 338.5 |
| W | 9 | 9 | 227.8 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 107 | `test_the_checklist_is_the_alert_events_minus_withdrawals_grouped_by_kind` | 29 | 697.9 | R1 | `checklist.items` (checklist.py:60); seconds are the store replay charge | read | store_r |
| 556 | `test_each_panel_is_its_sections_slice_byte_for_byte` | 29 | 145.5 | R1 | `checklist.panels` (checklist.py:252) over `render.page_parts` computed per test | read | store_r |
| 165 | `test_a_check_round_trips_through_the_stream_and_a_replay` | 1 | 136.7 | R2 | `BriefRun.operator` + `_put_back` (web.py:331-390); two fresh live runs | read | fresh,live |
| 221 | `test_a_check_mid_run_keeps_every_alert_id_and_withdrawal` | 1 | 131.7 | R2 | `BriefRun._on_event`/`_put_back` (web.py:331-369); a fresh patched replay plus a live run | read | fresh,live |
| 577 | `test_the_panels_route_serves_the_static_slices` | 1 | 75.9 | W | /panels route; fresh live run | read | fresh,live |
| 306 | `test_checking_gates_nothing` | 1 | 72.0 | W | /page before and after a tick | read | fresh,live |
| 714 | `test_report_route_runs_with_no_checks_file` | 1 | 69.1 | W | /report route; fresh live run | read | fresh,live |
| 279 | `test_a_check_naming_no_item_is_refused` | 1 | 65.7 | R2 | `BriefRun.operator` (web.py:371-382) over `checklist.item_ids` (checklist.py:128); fresh live run | read | fresh,live |
| 342 | `test_the_replay_banner_is_on_a_replayed_serve_and_off_a_live_one` | 1 | 7.7 | W | shell banner on two serves | read | fresh,live |
| 607 | `test_the_wind_field_marks_the_records_cell_and_names_its_legend` | 29 | 4.4 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 417 | `test_the_layer_control_is_docked_open_and_lists_the_defaults_table` | 29 | 1.9 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 629 | `test_no_arrow_is_drawn_for_a_cell_read_at_another_hour` | 1 | 1.5 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,subproc |
| 485 | `test_a_page_opened_from_a_file_opens_on_the_topographic_map_and_says_why` | 1 | 1.4 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,subproc |
| 323 | `test_the_ics201_carries_the_operator_checks_annex` | 29 | 0.6 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 513 | `test_the_chips_are_below_the_map_in_dom_order` | 29 | 0.4 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 525 | `test_the_live_strip_and_guide_chips_sit_below_the_map` | 1 | 0.1 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 399 | `test_the_banner_names_a_range_when_the_records_span_days` | 1 | 0.1 | R1 | `L.when`, `checklist.recorded_dates` | rule | store_r |
| 451 | `test_the_layer_control_keeps_the_load_reads_protected_places` | 1 | 0.1 | R1 | `load_read.parse` | rule |  |
| 680 | `test_the_live_page_cannot_post_a_question` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 97 | `test_the_scope_is_the_28_committed_briefs` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 696 | `test_the_entry_form_still_answers_after_the_change` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule |  |
| 294 | `test_a_checks_file_of_another_brief_is_refused` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 662 | `test_the_f1_table_is_committed_and_names_the_dashed_cells` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |

#### `tests/test_hb158_less_at_once.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 12 | 152 | 705.9 |
| R2 | 1 | 1 | 0.1 |
| W | 9 | 9 | 211.6 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 267 | `test_every_empty_layer_reason_is_held_to_a_rule` | 29 | 695.5 | R1 | `layers.empty_disposition` (layers.py:3644) + `layers.build` per test; seconds mostly the store charge | read | store_r |
| 414 | `test_the_mcp_table_equals_the_evidence_logs_server_and_tool_calls` | 1 | 67.1 | W | /sources route; `data_sources.calls_from_events` (data_sources.py:478) is R1 underneath | read | fresh,live |
| 675 | `test_the_tabs_sit_on_one_line_at_1280` | 1 | 49.1 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 645 | `test_rows_are_one_line_at_1440` | 1 | 47.7 | W | headless Chrome over a fresh live run (`_probe`, cached per size) | read | chrome,fresh,live,subproc |
| 736 | `test_a_late_arrival_is_marked_and_counted_on_the_strip` | 1 | 47.7 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 435 | `test_the_brief_counts_its_calls_as_the_evidence_log_does` | 29 | 4.6 | R1 | `data_sources.calls_from_brief`, `data_sources.calls_from_events` | rule | store_r |
| 162 | `test_every_pre_task_label_is_still_on_the_page` | 29 | 2.0 | R1 | `tool.search` | rule |  |
| 340 | `test_no_stale_and_no_sited_on_the_static_page` | 29 | 1.9 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 313 | `test_each_layer_gap_is_a_data_gaps_item_worded_the_same` | 1 | 1.6 | R1 | `render.layer_gaps` | read | store_r |
| 105 | `test_every_drawn_layer_row_is_one_summary_line_over_its_detail` | 29 | 0.3 | R1 | `layers.row_name`, `render.esc` | rule |  |
| 391 | `test_an_old_source_says_how_old_whether_it_updates_and_what_to_do` | 1 | 0.1 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_r |
| 446 | `test_the_tabs_are_six_in_plain_words_and_the_sources_view_holds_the_log` | 1 | 0.0 | R1 | `web.shell_html` | rule |  |
| 281 | `test_csx_day_sorts_its_empty_layers_into_none_gaps_and_unlisted` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 373 | `test_a_section_mark_on_the_static_page_is_retrieved_with_its_call_end` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 126 | `test_the_zone_rows_read_the_erg_distance_in_the_held_units` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 706 | `test_the_strip_marks_equal_the_evidence_logs_channels` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 657 | `test_every_group_head_and_the_verify_items_are_in_view_at_1440` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 330 | `test_a_gap_reason_no_rule_matches_is_shown_never_hidden` | 1 | 0.0 | R1 | `layers.empty_disposition` | rule |  |
| 357 | `test_the_three_states_have_three_shapes_and_their_own_words` | 1 | 0.0 | R1 | `render.state_mark` | rule |  |
| 684 | `test_no_status_word_but_the_three_states_and_recorded_reaches_a_status_place` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 724 | `test_the_checklist_waits_for_the_critical_set_then_shows` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 752 | `test_the_wind_chip_reports_the_clock_and_its_buttons_move_it` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |

#### `tests/test_hb155_siting.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 21 | 27 | 245.5 |
| R2 | 13 | 19 | 410.9 |
| W | 1 | 1 | 49.3 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 397 | `test_on_the_pair_three_points_outside_every_drawn_hazard_and_the_sweep` | 3 | 231.2 | R1 | `siting.exclusion`/`siting.inside` (siting.py:135); seconds are a fresh live run per brief (module @cache `_brief`, test_hb155_siting.py:45-56), not the store | read | fresh,live |
| 643 | `test_a_moved_point_round_trips_through_the_stream_and_a_replay` | 1 | 86.9 | R2 | `BriefRun.site` + `_put_back_other` (web.py:249-286, 351-360); two fresh live runs | read | fresh,live |
| 680 | `test_a_wind_record_change_marks_the_points_review_and_a_time_step_does_not` | 1 | 82.5 | R2 | `BriefRun._site_follow` review branch (web.py:240-247); two fresh live runs | read | fresh,live |
| 735 | `test_the_radius_event_round_trips_through_a_replay` | 1 | 81.1 | R2 | `BriefRun.area` + `_put_back_other` (web.py:288-325, 351-360); two fresh live runs | read | fresh,live |
| 812 | `test_the_live_block_moves_a_point_from_a_listed_candidate` | 1 | 49.3 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 762 | `test_the_site_route_refuses_what_is_not_a_move` | 1 | 41.5 | R2 | `BriefRun.site` validation (web.py:258-267) + /site route (web.py:1294-1317); fresh live run | read | fresh,live |
| 709 | `test_a_radius_step_in_hand_makes_no_request_and_one_not_in_hand_reads_not_recorded` | 1 | 41.0 | R2 | `BriefRun.area` (web.py:288-313) + /area route (web.py:1320-1335); fresh live run | read | fresh,live |
| 749 | `test_a_live_step_past_the_data_reads_that_box_and_sends_the_facilities` | 1 | 40.0 | R2 | `BriefRun.area` live branch (web.py:311-316); fresh live run | read | fresh,live |
| 661 | `test_a_point_moved_into_the_exclusion_raises_its_warning_naming_the_layer` | 1 | 37.0 | R2 | `BriefRun._site_follow` (web.py:206-247) over `siting.move` (siting.py:769); fresh live run | read | fresh,live |
| 167 | `test_the_committed_pack_is_what_the_builder_derives` | 1 | 10.9 | R1 | `build_packs.build_packs` (scripts) re-derived | read |  |
| 183 | `test_a_rule_with_neither_a_quote_nor_a_record_is_refused` | 1 | 2.3 | R1 | `bp.build_siting_rules`, `bp.load_config` | rule |  |
| 433 | `test_the_layer_draws_three_fgdc_symbols_with_suggested_popups` | 3 | 0.7 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | fresh,live |
| 592 | `test_the_fetched_area_ring_is_the_largest_box_in_hand` | 3 | 0.5 | R1 | `derive._metres` | rule | fresh,live |
| 221 | `test_a_dense_gas_class_excludes_lower_ground_and_a_non_dense_class_does_not` | 1 | 0.2 | R1 | `siting.exclusion`, `siting.inside` | rule |  |
| 582 | `test_at_first_paint_one_of_each_class_is_in_the_maps_bounds` | 3 | 0.2 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | fresh,live |
| 324 | `test_routes_avoid_the_exclusion_and_change_when_a_point_moves` | 1 | 0.2 | R1 | `derive._plane`, `derive.area_radius_m` | rule |  |
| 256 | `test_no_suggested_point_lies_in_the_exclusion_area_seeded` | 1 | 0.1 | R1 | `siting.exclusion`, `siting.inside` | rule |  |
| 205 | `test_the_sweep_widens_with_the_spread` | 1 | 0.1 | R1 | `siting.exclusion` | rule |  |
| 302 | `test_the_no_candidate_case_prints_its_line_and_is_a_gap` | 1 | 0.0 | R1 | `layers.empty_disposition` | rule |  |
| 311 | `test_one_missing_point_is_its_own_data_gaps_item` | 1 | 0.0 | R1 | `layers.siting_gaps` | rule |  |
| 368 | `test_a_route_row_carries_a_directions_link_from_coordinates_alone` | 1 | 0.0 | R1 | `siting.derive` | rule |  |
| 468 | `test_the_ics201_names_the_three_points_as_suggested` | 3 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 244 | `test_unheld_terrain_is_said_on_the_label_not_read_as_no_low_ground` | 1 | 0.0 | R1 | `siting.exclusion` | rule |  |
| 417 | `test_a_point_outside_the_exclusion_is_never_reached_by_the_modelled_cloud` | 1 | 0.0 | R1 | `siting.arrival_at`, `siting.exclusion` | rule | fresh,live |
| 154 | `test_every_pack_rule_has_a_held_quote_or_an_operator_record` | 1 | 0.0 | R1 | `P.load_app_pack` | rule |  |
| 477 | `test_the_arrival_line_reaches_the_suggested_points` | 1 | 0.0 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | fresh,live |
| 784 | `test_the_shell_inlines_the_siting_script_and_prints_no_sited_block` | 1 | 0.0 | R1 | `web.shell_html` | rule |  |
| 280 | `test_a_candidate_whose_route_to_the_edge_crosses_the_exclusion_is_dropped` | 1 | 0.0 | R1 | `derive._unplane`, `derive.area_radius_m` | rule |  |
| 523 | `test_every_facility_in_the_radius_is_kept_an_empty_class_widens_to_its_nearest` | 1 | 0.0 | R1 | `derive.nearby_services`, `render._widened_lines` | rule |  |
| 562 | `test_on_the_pair_every_kept_service_is_within_the_radius_or_its_class_nearest` | 3 | 0.0 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | fresh,live |
| 409 | `test_csx_day_has_no_suggested_point_inside_the_aegl1_band` | 1 | 0.0 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | fresh,live |
| 491 | `test_the_brush_fire_draws_no_point_and_no_block` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 603 | `test_stage_two_keeps_the_kept_rows_and_only_grows_what_lies_beyond` | 1 | 0.0 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | fresh,live |
| 503 | `test_the_area_default_is_10_miles_and_traffic_is_paired_unless_set` | 1 | 0.0 | R1 | `derive.area_radius_m`, `derive.traffic_radius_m` | rule |  |
| 791 | `test_the_siting_group_and_rows_are_configured_as_addendum_05_says` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |

#### `tests/test_hb189_night_clock.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 9 | 156 | 634.9 |
| R2 | 6 | 66 | 14.4 |
| W | 1 | 16 | 1.8 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 136 | `test_every_dense_brief_has_a_stable_hour_in_its_horizon` | 13 | 435.6 | R1 | `derive.stability_hours` (derive.py:2903) read off `brief.derived`; seconds are the store charge | read | store_b |
| 351 | `test_no_count_is_lower_than_the_moving_clouds_own` | 13 | 95.6 | R1 | `threat.build` (threat.py:403) computed per test | read | store_b,threat |
| 195 | `test_every_timed_row_is_from_the_run_and_says_its_setting` | 13 | 93.8 | R1 | `threat.build` (threat.py:403) computed per test | read | store_b,threat |
| 163 | `test_the_cloud_is_drawn_from_a_1_25_m_run_read_hour_by_hour` | 13 | 3.8 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 271 | `test_the_planning_area_contains_both_parts` | 13 | 3.4 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 366 | `test_the_headline_names_the_action_levels_and_the_band_below_it` | 13 | 2.7 | R1 | `D_layers._Ctx`, `D_layers.modelled_figure` | rule | store_b |
| 398 | `test_the_checklist_line_names_the_clock_and_the_setting` | 13 | 2.7 | R1 | `AG.load_config`, `AG.stable_line` | rule | store_b |
| 150 | `test_the_hours_match_the_held_table` | 1 | 1.9 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 295 | `test_the_two_parts_are_told_apart_without_colour` | 13 | 1.9 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 325 | `test_no_candidate_block_stands_on_the_aegl1_band` | 13 | 1.8 | R1 | `D._metres`, `D._outer` | rule | store_b |
| 429 | `test_no_brief_without_a_stable_hour_moved_but_its_tevv_page` | 16 | 1.8 | W | drives a route, a run, Chrome or a subprocess | rule | subproc |
| 230 | `test_no_level_is_drawn_or_counted_past_the_time_bound` | 13 | 1.8 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 392 | `test_no_page_says_the_moving_cloud_is_resolved_converged_or_validated` | 52 | 1.7 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 250 | `test_where_time_stops_a_level_the_page_says_it_is_open` | 13 | 1.7 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 207 | `test_the_cloud_is_on_the_first_view_with_its_setting_stated` | 13 | 0.9 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 343 | `test_the_page_calls_them_candidate_blocks` | 13 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |

#### `tests/test_hb154_shell.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 11 | 123 | 33.3 |
| R2 | 0 | 0 | 0.0 |
| W | 14 | 16 | 598.5 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 236 | `test_the_document_never_scrolls_and_the_regions_sit_in_one_row` | 2 | 97.6 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 781 | `test_the_banner_stays_on_screen_with_columns_collapsed_and_at_phone_width` | 2 | 95.2 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 293 | `test_each_collapse_button_toggles_and_the_collapsed_checklist_counts_unticked` | 1 | 73.5 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,store_r,subproc |
| 688 | `test_the_head_route_names_the_material_container_place_time_and_wind` | 1 | 70.0 | W | /head route; fresh live run | read | fresh,live |
| 513 | `test_the_sources_route_serves_the_table_and_adds_no_call` | 1 | 67.4 | W | /sources route; fresh live run | read | fresh,live,store_r |
| 793 | `test_the_print_view_is_the_ics201_under_the_exercise_banner` | 1 | 49.7 | W | Chrome print to PDF over a fresh live run | read | chrome,fresh,live,subproc |
| 739 | `test_at_phone_width_the_regions_stack_and_a_plain_wheel_scrolls_the_page` | 1 | 49.1 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 705 | `test_below_the_collapse_width_the_layers_start_collapsed` | 1 | 48.1 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 325 | `test_a_tab_opens_the_body_to_its_share_and_hide_closes_it` | 1 | 47.2 | W | headless Chrome over a fresh live run | read | chrome,fresh,live,subproc |
| 541 | `test_the_static_page_carries_the_data_sources_annex` | 29 | 24.5 | R1 | `data_sources.rows`/`table_html` (data_sources.py:81,587) | read | store_r |
| 552 | `test_the_commanders_report_carries_the_data_sources_annex` | 1 | 4.4 | R1 | `data_sources.annex_html` (data_sources.py:621), `render.report_html` | read | store_r |
| 411 | `test_the_data_sources_rows_are_the_evidence_logs_channels_each_with_one_of_four` | 29 | 3.5 | R1 | `data_sources.rows` | rule | store_r |
| 827 | `test_a_form_built_brief_is_marked_unless_the_configuration_says_otherwise` | 1 | 0.6 | W | drives a route, a run, Chrome or a subprocess | rule |  |
| 756 | `test_every_live_and_static_page_carries_the_exercise_banner_first` | 29 | 0.5 | R1 | `web.shell_html` | rule |  |
| 596 | `test_the_layer_rows_sit_under_their_plain_headings` | 29 | 0.4 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 389 | `test_the_served_page_swaps_every_section_and_moves_the_maps_parts` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 643 | `test_the_checklist_heads_with_its_purpose_and_reserves_the_wind_slot_and_sited` | 1 | 0.0 | R1 | `web.shell_html` | rule |  |
| 571 | `test_the_view_and_overlay_buttons_match_the_layers_that_exist` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 868 | `test_the_shell_offers_no_menu_and_no_settings_surface` | 1 | 0.0 | R1 | `web.shell_html` | rule |  |
| 345 | `test_every_section_of_the_old_page_has_one_place_in_the_shell` | 1 | 0.0 | R1 | `web.shell_html` | rule |  |
| 261 | `test_first_paint_has_the_regions_the_tab_bar_a_closed_body_and_both_columns_open` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 633 | `test_a_layer_in_no_group_stops_the_render` | 1 | 0.0 | R1 | `render._grouped_rows` | rule |  |
| 672 | `test_a_checklist_item_carries_at_most_one_action_button` | 1 | 0.0 | W | drives a route, a run, Chrome or a subprocess | rule | chrome,fresh,live,subproc |
| 456 | `test_the_four_outcomes_are_read_from_the_channel_state_and_reason` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 480 | `test_an_unreachable_source_carries_its_data_gaps_item_word_for_word` | 1 | 0.0 | R1 | `data_sources.rows`, `data_sources.table_html` | rule |  |

#### `tests/test_hb132_load_read.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 19 | 103 | 447.6 |
| R2 | 2 | 30 | 72.0 |
| W | 1 | 1 | 80.3 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 311 | `test_every_committed_brief_keeps_its_numbers_and_receipts_in_every_section` | 29 | 414.7 | R1 | `load_read.held` (load_read.py:274); seconds are the store charge | read | store_b |
| 382 | `test_the_live_stream_and_the_static_page_carry_the_same_read` | 1 | 80.3 | W | one fresh replay's stream against its page (the replay is the subject) | read | fresh |
| 395 | `test_a_seeded_duplicate_is_cut_in_the_stream_and_the_page_alike` | 1 | 70.1 | R2 | `publish` applying `load_read.apply_text` inside `assemble` (orchestrator.py:865-899); fresh seeded run | read | fresh |
| 327 | `test_the_commanders_report_prints_the_ics201_sections_text_after_the_cuts` | 29 | 18.6 | R1 | `render.report_html` | read | store_b |
| 339 | `test_a_cut_made_to_the_ics201_section_is_made_to_the_report_too` | 1 | 13.8 | R1 | `load_read.apply_cuts` + `render.report_html` | read | store_b |
| 471 | `test_the_rules_find_what_hb115s_tool_finds_on_the_same_text` | 29 | 1.9 | R2 | a property of `assemble`'s output (orchestrator.py:535-) read off a replayed brief or its events (the run-shared store; in test_hb155 its module-cached live run); no named function | rule | store_b |
| 367 | `test_no_applied_cut_removes_a_sentence_a_test_pins` | 1 | 0.2 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 319 | `test_every_committed_briefs_read_is_its_record_and_replays_with_no_call` | 29 | 0.1 | R1 | `load_read.record`, `load_read.rules_sha256` | rule | store_b |
| 108 | `test_the_rules_hash_is_the_files_and_every_appendix_prints_it` | 1 | 0.1 | R1 | `load_read.rules_sha256` | rule |  |
| 245 | `test_r2s_seeded_pairs_replay_their_recorded_verdicts_with_no_call` | 1 | 0.0 | R1 | `load_read.judge_from_config` | rule |  |
| 254 | `test_r2_cuts_a_sentence_about_the_one_before_on_the_recorded_verdict` | 1 | 0.0 | R1 | `load_read.reader_from_config`, `model_author.visible_text` | rule |  |
| 197 | `test_a_cut_that_would_drop_a_number_or_a_receipt_is_proposed_not_applied` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 181 | `test_r3_and_r4_are_found_and_proposed_never_cut` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 270 | `test_a_replay_with_no_recorded_verdict_keeps_the_sentence_and_says_why` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 291 | `test_r2s_route_is_hb131rs_with_this_tasks_prompt_and_run_name` | 1 | 0.0 | R1 | `load_read.judge_from_config`, `model_author._sha` | rule |  |
| 92 | `test_the_rule_file_is_hb115s_four_rules_with_its_thresholds_and_patterns` | 1 | 0.0 | R1 | `load_read.rules` | rule |  |
| 123 | `test_r1_cuts_a_sentence_its_own_section_prints_twice_and_keeps_the_first` | 1 | 0.0 | R1 | `load_read.words`, `model_author.visible_text` | rule |  |
| 209 | `test_held_reads_numbers_as_hb131rs_check_does` | 1 | 0.0 | R1 | `load_read.held`, `model_author.numbers` | rule |  |
| 139 | `test_r1_proposes_a_duplicate_across_sections_under_two_headings_or_in_a_cell` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 161 | `test_r1_never_cuts_a_protected_place` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 216 | `test_a_sentence_spanning_markup_is_not_cut` | 1 | 0.0 | R1 | `load_read.cut_last` | rule |  |
| 229 | `test_the_narrative_and_the_report_take_the_same_cuts` | 1 | 0.0 | R1 | `load_read.apply_cuts`, `load_read.apply_text` | rule |  |

#### `tests/test_brief.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 8 | 8 | 0.4 |
| R2 | 0 | 0 | 0.0 |
| W | 1 | 29 | 571.6 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 45 | `test_each_committed_brief_equals_a_fresh_replay_build` | 29 | 571.6 | W | golden master: `cli.main --replay` end to end, byte-equal to docs/briefs/<sid> | read | fresh |
| 54 | `test_every_replayable_scenario_has_a_committed_brief` | 1 | 0.1 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 115 | `test_a_scenario_snapshot_resolves_through_the_manifest` | 1 | 0.1 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 121 | `test_a_replay_with_no_record_degrades_and_says_so` | 1 | 0.1 | R1 | committed artifact or config read (no code path but a read) | rule | fresh |
| 85 | `test_the_brief_opens_from_a_file_url` | 1 | 0.1 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 101 | `test_the_committed_brief_carries_its_labels_and_the_requesters_wind` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 78 | `test_every_channel_reads_the_catalogs_rows_for_its_tool` | 1 | 0.0 | R1 | `catalog.rows_for_tool` | rule |  |
| 135 | `test_the_console_script_routes_brief_and_leaves_the_server` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule | fresh |
| 155 | `test_no_author_writes_only_the_servers_text` | 1 | 0.0 | R1 | `S.all_records`, `S.read_entity` | rule |  |

#### `tests/test_hb130_event_stream.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 7 | 63 | 48.0 |
| R2 | 3 | 3 | 236.2 |
| W | 10 | 12 | 285.3 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 240 | `test_a_map_degraded_after_the_derivations_settles_again` | 1 | 155.9 | R2 | `degrade_two_winds` + `publish` in `assemble` (orchestrator.py:865-936); fresh patched replay + live run | read | fresh,live |
| 121 | `test_a_replayed_briefs_event_sequence_is_the_same_on_two_runs` | 1 | 128.9 | W | determinism of two whole fresh replays | read | fresh |
| 291 | `test_the_sse_route_streams_the_replay_with_no_network_and_no_call` | 1 | 74.9 | W | /events SSE route; fresh live run | read | fresh,live,store_r |
| 309 | `test_a_reconnect_with_last_event_id_is_sent_what_follows` | 1 | 66.0 | W | SSE Last-Event-ID via `BriefRun.follow` (web.py:420-437); fresh live run | read | fresh,live |
| 464 | `test_an_author_with_its_own_text_streams_narrative_and_noauthor_none` | 1 | 53.8 | R2 | narrative emission in `publish` (orchestrator.py:890-899); fresh replay with an author | read | fresh,store_r |
| 216 | `test_the_seeded_two_winds_brief_streams_its_map_degraded_naming_both_winds` | 1 | 26.5 | R2 | `degrade_two_winds` in `assemble` (orchestrator.py:923-936) over `wind_record.check`; fresh patched replay | read | fresh |
| 131 | `test_every_sections_last_fragment_is_the_static_pages_byte_for_byte` | 29 | 24.3 | R1 | `render.page_html` over the stored events | read | store_r |
| 153 | `test_the_cue_alerts_are_the_cue_blocks_lines_in_order` | 29 | 23.8 | R1 | `layers.cue_lines` (layers.py:3558) | read | store_r |
| 186 | `test_a_degraded_channel_streams_its_state_and_the_d2_label` | 1 | 10.6 | W | /events route | read | fresh,live,store_r |
| 168 | `test_the_committed_events_evidence_is_a_fresh_replays` | 1 | 3.4 | W | evidence tool over the stored events | read | store_r |
| 388 | `test_a_foreign_host_or_origin_is_refused_on_every_route` | 3 | 0.9 | W | drives a route, a run, Chrome or a subprocess | rule | live |
| 400 | `test_the_pages_own_origin_and_localhost_are_allowed` | 1 | 0.3 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 318 | `test_an_unknown_brief_is_not_found` | 1 | 0.2 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 324 | `test_a_run_that_raises_ends_the_stream_with_run_failed_and_page_500` | 1 | 0.1 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 340 | `test_the_shell_holds_the_strip_and_every_section_pending_in_render_order` | 1 | 0.1 | W | drives a route, a run, Chrome or a subprocess | rule | fresh,live |
| 486 | `test_the_cli_takes_exactly_one_of_out_and_serve` | 1 | 0.0 | R1 | `cli.main` | rule | fresh |
| 412 | `test_the_port_is_none_hb115_found_taken_or_assigned` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 445 | `test_a_host_off_loopback_is_refused` | 1 | 0.0 | R1 | `web.bind` | rule |  |
| 422 | `test_a_taken_port_is_refused_naming_the_port` | 1 | 0.0 | R1 | `web.bind` | rule |  |
| 433 | `test_a_free_port_is_bound_and_listening_before_ready` | 1 | 0.0 | R1 | `web.bind` | rule |  |

#### `tests/test_hb172_stable_layer_rerecord.py`

| class | functions | tests | seconds |
|---|---:|---:|---:|
| R1 | 6 | 152 | 478.2 |
| R2 | 0 | 0 | 0.0 |
| W | 2 | 2 | 38.9 |

| line | test | n | s | class | rule / what it drives | classed by | heavy kinds reached |
|---:|---|---:|---:|---|---|---|---|
| 221 | `test_every_record_is_named_by_its_request_and_rederives_from_its_response` | 73 | 473.9 | R1 | `scichem.derive` (scichem.py:1378) on each held record (73 records, genuine compute) | read | rederive |
| 300 | `test_the_records_before_and_after_rederive` | 1 | 37.1 | W | evidence tool over git history (`_git_base_held`) | read | subproc |
| 229 | `test_a_night_record_is_on_the_stable_classes_pgt_layer` | 36 | 2.6 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 310 | `test_the_night_timelines_before_and_after_rederive` | 1 | 1.9 | W | evidence tool over git history | read | subproc |
| 261 | `test_the_stable_class_table_rederives` | 1 | 0.9 | R1 | evidence tool `rows`/`render` | read |  |
| 241 | `test_a_day_record_keeps_the_calculated_layer_and_its_key` | 37 | 0.7 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 250 | `test_each_night_brief_draws_its_re_recorded_record` | 4 | 0.1 | R1 | committed artifact or config read (no code path but a read) | rule |  |
| 215 | `test_the_held_records_are_the_day_ones_and_the_re_recorded_night_ones` | 1 | 0.0 | R1 | committed artifact or config read (no code path but a read) | rule |  |

## Job 3: does hazbrief have the anti-pattern?

**Yes, in a replay form, and it is half-treated.** The general fixture is one full brief: a replay of the
recorded evidence store through every channel, derivation and render of `orchestrator.assemble`
(orchestrator.py:535-), 2 to 120 s per brief under gate load. It is not a scratch repository and not a
subprocess per test. Tests that reach a full brief one of three ways (run-shared store, their own fresh
assembly, a live run) are 1,507 of 8,789 tests (17 %) and hold 9,832 of 14,351 test-seconds (68.5 %). Seldon's
AD-041 figure was 28 % of tests holding 78 %.

How far along:
1. **Repeating the general fixture per module: fixed.** HB-223 (2026-11-24, `docs/evidence/hb223/README.md`) moved 30
   files onto a store that replays each committed brief once per run. 982 tests now read their brief from
   it at 0.0-0.2 s each. The run still pays 58 replays (about 1,375 s of compute by the per-brief maxima) plus
   about 2,476 s of other workers blocked on those locks. `test_brief.py` replays all 29 a third time (572 s).
2. **Testing the rule without the fixture: not begun.** 1,052 tests in 31 files load a 2.5-10 MB replayed brief
   to check one field or one pure function (`checklist.items`, `layers.empty_disposition`, `load_read.held`,
   `derive.stability_hours`, `data_sources.rows`). That costs little per test now, but it keeps the 58 replays on
   every run's critical path.
3. **A fresh whole run per test: still there, in 8 files.** The live-page tests construct
   `web.BriefRun(sid, start)` with `start` = a fresh `assemble`. 89 tests take 3,450 s (24.0 %), and 46 of them
   take 37-254 s each. 37 of the 89 (1,917 s) check a rule that is either a pure function or a method on
   `BriefRun`, not the stream.

Not the anti-pattern (genuine work, kept separate):
- re-deriving held engine records with `scichem.derive`, frames and tables: 805 s (5.6 %);
- `threat.build` per test: 564 s (3.9 %);
- the seed-store data pass in `test_evidence_replay`: 243 s;
- the suite collected twice in `test_hb194_serial_step`: 192 s;
- kill/resume subprocesses: about 230 s.

Chrome alone is small (182 s). The 13 Chrome tests in hb154/hb158 that take about 48 s each start a fresh
live run first, and JUnit cannot split the run's time from the browser's.

### The first seam

**`web.BriefRun`'s injected `start` (web.py:162-170, called at web.py:403-410).** Tests pass a fresh
`orchestrator.assemble` through `_start`/`_client` in these places:
- test_hb131_panels.py:141-155
- test_hb141_checklist.py:66-78
- test_hb154_shell.py's `_start`, which test_hb155_siting.py:48 and :622 and test_hb158_less_at_once.py import

The fix is a test-side `start` that feeds the run-shared copy (`R.replayed(sid)`) through `on_event` and
`on_brief`. The page then gets the same stream with no assembly. Measured seconds behind it: **89 live-run
tests in 8 files, 3,450 s (24 % of test-seconds; 2,687 s in the parallel step, 763 s in the load_sensitive
step).** The share that is plainly safe is the 37 R1/R2 tests, 1,917 s:
- hb131's six /ask refusal tests, 641 s. Their rule is `model_author.parse_answer`/`check_answer`/`_check_view`
  (model_author.py:280-370), so they can call these directly on `_view(CSX)`, which the store already serves.
- hb141's check tests over `BriefRun.operator` (web.py:371-390).
- hb155's site and area tests over `BriefRun.site`/`area`/`_site_follow` (web.py:206-325).
- hb155's per-brief `_brief` (test_hb155_siting.py:45-56), 231 s.

Limits, from the code:
- `assemble` keys its withdrawals on the ids `emit` returns (orchestrator.py:886-889). `_put_back` (web.py:331-349)
  shifts those ids when a recorded check lands mid-stream. So the canned feed is exact only when no recorded
  check is put back before the run ends. `test_a_check_mid_run_keeps_every_alert_id_and_withdrawal` and
  `test_a_record_is_served_while_the_run_is_live` (which reads `BriefRun.live` mid-run) stay fresh.
- HB-223 kept the live runs fresh on the ground that "their subject is the stream as the page receives it".
  That holds for the W tests (SSE, reconnect, determinism). It does not hold for the 37 tests above, whose
  subject is a validation rule.

Second seam, behind it: assert the per-brief rules on the committed artifacts or on small seeded inputs
instead of the replayed brief. That would take the 58 store replays (about 3,851 charged seconds,
including waits) off the run. The only test whose subject is the replay itself is the golden master
(`test_brief.py`).

Side finding: `test_hb131_panels.py:873-875`, `test_the_twenty_recorded_questions_replay_with_no_call`, is
`xfail(strict=True)` on stale evidence (Issue 4efd2903) and still spends 46.7 s per gate running the
evidence tool to its expected failure.
