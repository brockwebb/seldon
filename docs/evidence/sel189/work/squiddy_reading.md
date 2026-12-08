# SEL-189 reader: squiddy, where the test time goes

**Date:** 2026-12-08. **Repository read:** `/Users/brock/GitHub/squiddy` at `8bc80a37` (main, 2026-12-08). **Method:**
reading only. No test, kit pass or pytest was run anywhere, and nothing in squiddy was changed. The ledger, the RESULTs,
the evidence folders and the JUnit files below were read with small scripts under `docs/evidence/sel189/tools/readers/` (copied from /tmp/sel189/). Fifteen test files
were classified by reading: ten by this session through two read-only subagents, and five more (the slowest by
seconds) by a third subagent. Their tables are reproduced and spot-checked below; the checked claims are listed in
section 5.

## 0. Correction to the brief: squiddy has per-test seconds on record

The brief said no per-test JUnit record exists. Four exist, all from before DN-062 removed the nested re-run:

| record | what | commit, date | host | path |
|---|---|---|---|---|
| SQ-141 C.1, plain run, JUnit | per-test seconds for every test, 2,883 tests, 4,603.6 s | `958cc89d`, 2026-11-15 | contended (SQ-141 Part B) | `~/.cache/squiddy/sq141/full_plain/junit.xml`; per-file table committed at `docs/evidence/sq141/groups.json` and `groups.md` |
| SQ-141 footprint run | per-test seconds under coverage, plus the files each test executed | `958cc89d`, 2026-11-15 | contended, coverage-instrumented (5,975 s) | `docs/evidence/sq141/footprint.json.gz` |
| SQ-140 A.2, `--durations=60 --durations-min=5` | 60 slowest, 3,094.6 s | `ceb48b24`, 2026-11-14 | uncontended (nice 5, host load 2.8 cores) | `~/.cache/squiddy/sq140/a2_ceb48b2/outside/pytest_4105600719.log` lines 1873-1934; RESULT `cc_tasks/2026-11-14_SQ-140_…_RESULT.md:70-90` |
| SUITE-001 A.4, `--durations=25` | 25 slowest, 1,556.7 s | `540333f`, 2026-10-22 | not stated | `cc_tasks/2026-10-22_SUITE-001_…_RESULT.md:24, 48-57` |

None of them is newer than 2026-11-15. The 829 tests added since then have no per-test seconds; sections 2 and 3 count
markers statically over the current tree for them.

## 1. Job 1: the ledger, and the per-test record

### 1.1 Per day, from `kit/ledger/passes.jsonl` (159 lines: 114 `kit_suite_pass`, 45 `kit_suite_fail`)

"Collected" is passed + skipped + xfailed + failed + errors of the line's first run. "Seconds" is the median of the
line's runs: three runs per line to 2026-11-15 (`runs: 3`), one after that (DN-061). The ledger's `seconds` come from
`time.monotonic`, which does not advance while macOS sleeps (SQ-140 A.1).

| day | passes | collected (min-max) | passed (last) | seconds, median (min-max) | s/test, median (min-max) |
|---|---:|---|---:|---|---|
| 2026-10-11 | 5 | 1,970-1,984 | 1,981 | 1,274 (1,262-1,286) | 0.644 (0.640-0.648) |
| 2026-10-12 | 7 | 1,985-2,043 | 2,040 | 1,280 (1,255-1,426) | 0.643 (0.630-0.717) |
| 2026-10-13 | 4 | 2,070-2,085 | 2,082 | 1,304 (1,289-1,376) | 0.628 (0.622-0.660) |
| 2026-10-14 | 2 | 2,117-2,119 | 2,116 | 1,429 (1,423-1,434) | 0.675 (0.672-0.677) |
| 2026-10-15 | 1 | 2,122 | 2,119 | 1,433 | 0.675 |
| 2026-10-16 | 1 | 2,126 | 2,123 | 1,428 | 0.672 |
| 2026-10-17 | 2 | 2,131-2,132 | 2,129 | 1,465 (1,456-1,473) | 0.687 (0.683-0.691) |
| 2026-10-22 | 1 | 2,205 | 2,202 | 1,547 | 0.702 |
| 2026-10-27 | 2 | 2,318-2,358 | 2,355 | 1,635 (1,597-1,673) | 0.700 (0.677-0.722) |
| 2026-10-29 | 1 | 2,552 | 2,549 | 2,160 | 0.846 |
| 2026-10-30 | 2 | 2,601-2,626 | 2,623 | 2,158 (2,137-2,179) | 0.826 (0.822-0.830) |
| 2026-11-07 | 2 | 2,823-2,825 | 2,822 | 2,419 (2,370-2,467) | 0.856 (0.840-0.873) |
| 2026-11-10 | 1 | 2,846 | 2,842 | 2,438 | 0.856 |
| 2026-11-13 | 2 | 2,850-2,856 | 2,853 | 2,552 (2,505-2,598) | 0.894 (0.879-0.910) |
| 2026-11-14 | 1 | 2,872 | 2,869 | 2,790 | 0.972 |
| 2026-11-15 | 3 | 2,883-2,894 | 2,891 | 3,491 (2,843-4,010) | 1.211 (0.982-1.388) |
| 2026-11-26 | 4 | 2,902-2,914 | 2,911 | 1,664 (1,571-1,707) | 0.571 (0.541-0.586) |
| 2026-11-27 | 17 | 2,929-3,116 | 3,113 | 2,186 (1,609-3,448) | 0.716 (0.549-1.128) |
| 2026-11-28 | 9 | 3,147-3,194 | 3,191 | 2,167 (1,837-3,186) | 0.688 (0.584-1.007) |
| 2026-11-29 | 13 | 3,205-3,278 | 3,275 | 3,590 (2,830-4,317) | 1.095 (0.883-1.332) |
| 2026-11-30 | 15 | 3,287-3,365 | 3,362 | 4,165 (2,145-4,625) | 1.259 (0.652-1.390) |
| 2026-12-01 | 10 | 3,377-3,385 | 3,379 | 3,933 (3,048-5,781) | 1.164 (0.901-1.712) |
| 2026-12-02 | 9 | 3,385-3,441 | 3,438 | 3,426 (2,724-6,704) | 1.012 (0.798-1.981) |
| 2026-12-03 | 16 | 3,441-3,562 | 3,559 | 3,697 (3,188-4,439) | 1.038 (0.895-1.290) |
| 2026-12-04 | 15 | 3,563-3,618 | 3,615 | 3,421 (2,812-3,964) | 0.958 (0.788-1.111) |
| 2026-12-05 | 12 | 3,618-3,702 | 3,699 | 4,317 (3,843-5,568) | 1.183 (1.054-1.514) |
| 2026-12-06 | 2 | 3,708-3,712 | 3,709 | 4,207 (3,758-4,656) | 1.134 (1.012-1.256) |

### 1.2 Growth of seconds per test, by phase

| phase | ledger lines | passes | collected, first-last | s/test median | s/test IQR | seconds median |
|---|---|---:|---|---:|---|---:|
| A: 10-11 to 10-27, `runs: 3`, PA-001 nested re-run present | 1-25 | 25 | 1,970-2,358 | 0.647 | 0.640-0.677 | 1,306 |
| B: 10-29 to 11-15, nested re-run growing (595 s to 1,278 s) | 26-37 | 12 | 2,552-2,894 | 0.876 | 0.841-0.980 | 2,486 |
| C: 11-26 to 11-28, nested re-run gone (DN-062, `288b61a7`) | 38-67 | 30 | 2,902-3,194 | 0.703 | 0.586-0.822 | 2,144 |
| D: 11-29 to 12-01 | 68-104 | 37 | 3,205-3,382 | 1.148 | 1.019-1.279 | 3,875 |
| E: 12-02 to 12-06 | 105-159 | 55 | 3,385-3,712 | 1.032 | 0.953-1.185 | 3,655 |

- **A to B, 0.647 to 0.876 s/test (+35 %).** SQ-140 A.4 explains it. There is one step at `d31501c7` (2026-10-29: +34 %
  in seconds for +194 tests). Otherwise the rise is the PA-001 test growing with the launcher-adjacent files it
  re-ran: 595 s on 2026-10-09, 641.5 s on 2026-10-22 (SUITE-001), 1,278.5 s on 2026-11-14 (SQ-140).
- **B to C, a drop to 0.703 s/test and 1,571-1,707 s on 2026-11-26.** This is DN-062 (SQ-142), which replaced the
  nested re-run of 68 files (1,227 tests, 41 % of a run) with an in-session guard (`tests/claude_guard_plugin.py`).
  Ledger line 38 (`57c596b3`) is the first pass that contains `288b61a7`. Line 37 (`82e752da`, 2,842 s) has the same
  commit message but an earlier, pre-rebase SHA.
- **C to D/E, 0.70 to 1.03-1.15 s/test (+47-63 %) in ten days, with +518 tests.** The ledger cannot separate new slow
  tests from host load, and the same collected count shows the host-load effect directly:

| collected | passes at that count | seconds min-max | max/min |
|---:|---:|---|---:|
| 3,377 | 4 | 3,738-5,781 | 1.55 |
| 3,567 | 5 | 2,812-3,964 | 1.41 |
| 3,563 | 4 | 2,890-3,821 | 1.32 |
| 3,461 | 4 | 3,198-3,842 | 1.20 |
| 2,995 | 5 | 2,081-2,520 | 1.21 |

  With the code unchanged, wall time varies by 1.2 to 1.55 times. That spread is as large as the whole C-to-E trend,
  and passes went from about 4 a day in phase A to 9-17 a day in phases C-E. SQ-166's task file
  (`cc_tasks/2026-12-01_SQ-166_…md:21`) already expects "runs near 3,900 s under load". The trend after 11-26 is
  therefore not attributable from the ledger.

### 1.3 What the per-test record says (SQ-141 JUnit, `958cc89d`, contended)

Excluding PA-001's nested test (1,802.9 s), the run was 2,868 tests in 2,800.7 s, 0.977 s/test. The time is extremely
concentrated:

| per-test seconds | tests | seconds | share of 2,800.7 s |
|---|---:|---:|---:|
| < 0.1 | 1,799 | 34.3 | 1.2 % |
| 0.1-0.5 | 567 | 124.5 | 4.4 % |
| 0.5-1 | 128 | 87.5 | 3.1 % |
| 1-2 | 186 | 289.1 | 10.3 % |
| 2-5 | 97 | 293.9 | 10.5 % |
| 5-10 | 39 | 290.0 | 10.4 % |
| 10-60 | 43 | 795.9 | 28.4 % |
| ≥ 60 | 9 | 885.5 | 31.6 % |

The median test takes 0.025 s and the 90th percentile 1.54 s. 52 tests (1.8 %) carry 60 % of the time. By file:
`test_x001_conformance.py` 446.9 s (16.0 %), `egress/test_egress_tier.py` 436.3 s (15.6 %), `test_sq102_extraction_record.py`
188.4 s (6.7 %), `test_sq086r_cost_one_rule.py` 154.8 s (5.5 %), `test_f001_runs.py` 131.6 s (4.7 %). Those five files are
48.5 % of the run without PA-001.

**Contention does not scale every test equally.** Comparing the uncontended SQ-140 durations log with the contended
SQ-141 JUnit for the same tests:

| test | uncontended s (SQ-140) | contended s (SQ-141) | × |
|---|---:|---:|---:|
| x001 `…in_the_library[pair_edges_complete]` | 52.6 | 176.8 | 3.4 |
| egress `test_planted_inc001_replay_fails_under_the_closed_network` | 29.2 | 66.7 | 2.3 |
| egress `test_arms_encoders_under_the_closed_network` | 13.3 | 40.1 | 3.0 |
| sq086r `test_replay_hb24_never_holds_over_8076_calls` | 80.8 | 91.9 | 1.1 |
| f001 `test_kill_acquire_mid_loop_resumes…` | 29.8 | 31.1 | 1.0 |
| sq102 `test_a_commit_that_grounds_claims_writes_no_record` | < 8.3 (not in top 60) | 183.5 | > 20 |
| whole run without PA-001 | 1,816.1 (0.633 s/test) | 2,800.7 (0.977 s/test) | 1.54 |

The tests that load a lot of memory are the ones that inflate: the real library export (x001) and the real
sentence encoder (egress). Pure computation (sq086r) and the factory runs (f001) barely move. This matches what
SQ-140 A.3 measured on the host: 18.5 GB of 32 GB wired, 15-24 GB of swap in use, and one run's nested pytest at
9.8 GB. The sq102 183 s result is an unexplained outlier; per the reading, the same path takes 0.6 s in its sibling
tests.

## 2. Job 2: heavy fixtures, by reading

### 2.1 The shared fixtures

- **`fixture_graph`** (`tests/conftest.py:354-378`) copies biblio's config, emitter, conformance file, control file,
  LinkML schema, the already-generated pydantic module and JSON schema, and the prompts into `tmp_path`. It writes an
  empty manifest and ledger, turns Neo4j off (`_store_free`, `:289-304`) and calls `load_graph`. Nothing is built:
  there is no `gen-pydantic` and no LinkML run. It costs file copies plus a YAML load.
- **`fixture_registry`** (`conftest.py:316-340`) does the same for the registry graph, plus two synthetic slices.
- **`_session_models_home`** (`:203-205`) is session-scoped: it builds the fake-`claude` models home once per session.
- **Autouse fixtures** (`:59-105`, `:208-232`, `:254-270`) are all monkeypatch/env work, or `sys.modules` resets on
  teardown. `_x001_plant` (`:254-270`) does nothing unless `SQUIDDY_X001_PLANT=livelock` is set. None is heavy. SQ-141
  C.3 notes the teardowns make `extract_daemon.py` a coverage dependency of every test, which matters for selection,
  not for seconds.
- **`kit_passed`** (`:117-128`) is a plain helper, not a fixture. It writes one fake ledger row and runs no suite.
- **`tests/f001_helpers.py`** provides the factory control template, the lessons intake, a 404 network stub and
  MockClient answers. The heavy part is what tests do with them: `fy.run(...)`.
- **`tests/egress/harness.py:77-136`** runs an entry point in a child under the closed network, with a PEP 578
  witness (`sitecustomize.py`).
- **`_tiny_kit`** (`tests/test_sq010_kit_pass.py:67`) is a scratch git repo with one commit and a `uv.lock`. It feeds
  `kitpass.record_pass`, which clones and runs a nested pytest per run (`squiddy/kitpass.py:1372-1647`).

### 2.2 Markers: regexes, and counts over the current tree

Counts are static: test files matching each regex anywhere in their source, and the `def test_` functions in those
files. The current tree has 296 test files and 3,231 test functions; the 3,712 collected tests include
parametrizations. The last three columns use the SQ-141 JUnit (older commit, contended, PA-001 excluded) for the
files present in it.

| kind | Python regex (applied to a file's source text) | files | test fns | JUnit files | JUnit seconds | share | s/test |
|---|---|---:|---:|---:|---:|---:|---:|
| scratch git repo / clone | `["']git["']\s*,\|\bgit init\b\|["']clone["']\|_git\(\|\bgit_repo\b` | 22 | 259 | 13 | 218.8 | 7.8 % | 1.60 |
| child process | `subprocess\.(?:run\|Popen\|check_output\|check_call\|call)\b\|os\.fork\(\|multiprocessing` | 75 | 990 | 51 | 910.8 | 32.5 % | 1.09 |
| `python -m` squiddy CLI | `sys\.executable\s*,\s*["']-m["']\|["']-m["']\s*,\s*["']squiddy\|["']squiddy["']\s*,\s*["'](?:init\|extract\|kit\|factory\|serve\|admit)` | 20 | 235 | 14 | 619.3 | 22.1 % | 3.71 |
| Neo4j / database | `\bneo4j\b\|bolt://\|GraphDatabase` | 8 | 149 | 7 | 58.2 | 2.1 % | 0.37 |
| fixture graph (copy, no build) | `\bfixture_graph\b\|\bfixture_registry\b` | 133 | 1,526 | 91 | 1,317.1 | 47.0 % | 1.00 |
| built graph / scaffold / LinkML | `write_graph\|render_config\|gen-pydantic\|gen_pydantic\|linkml\|init_graph\|from squiddy import init\b\|scaffold` | 46 | 654 | 30 | 445.7 | 15.9 % | 0.95 |
| `init.write_graph` alone | `write_graph\(` | 26 | 364 | 16 | 345.4 | 12.3 % | 1.41 |
| factory pipeline run | `\bfy\.run\(\|\bfactory\.run\(\|\bfy\.main\(` | 50 | 581 | 31 | 605.4 | 21.6 % | 1.31 |
| other pipeline entry | `run_dag\|make_dag\|extract_all\|factory\.run\b\|factory\.main\|daemon\.run\|cut_release\|release\.cut\|\bwrite\.write\b\|run_factory` | 7 | 112 | 5 | 76.2 | 2.7 % | 0.68 |
| real-tree files (graphs/, docs/, kit/) | `(?:ROOT\|REPO\|REPO_ROOT\|KIT)\s*/\s*["'](?:graphs\|docs\|kit\|cc_tasks\|logs)["']` | 48 | 808 | 40 | 1,230.5 | 43.9 % | 1.45 |
| real library graph | `make_ctx\(\s*["']graphs/library\|graphs["']\s*/\s*["']library\|load_graph\([^)]*library` | 39 | 667 | 37 | 1,179.3 | 42.1 % | 1.48 |
| encoder / model load | `SentenceTransformer\|sentence_transformers\|\bencoder\b\|\btorch\b` | 17 | 222 | 15 | 485.8 | 17.3 % | 2.18 |
| network / egress | `\bsocket\b\|urlopen\|requests\.(?:get\|post\|Session)\|httpx\|closed network\|egress` | 20 | 349 | 16 | 1,344.2 | 48.0 % | 3.07 |
| sleeps / timeouts | `time\.sleep\(\|\bsleep\(\|timeout\s*=\s*\d` | 60 | 804 | 41 | 769.7 | 27.5 % | 1.09 |
| kill / signal (§15.8 restart tests) | `SIGKILL\|os\.kill\(\|killpg\|signal\.SIG` | 45 | 598 | 35 | 602.6 | 21.5 % | 1.08 |
| nested pytest / record-pass | `["']pytest["']\s*[,\]]\|pytest\.main\(\|record_pass\(\|["']record-pass["']\|-m["']\s*,\s*["']pytest` | 15 | 173 | 9 | 138.9 | 5.0 % | 1.03 |
| `kitpass.record_pass` | `kitpass\.record_pass\(\|record_pass\(` | 8 | 103 | 5 | 124.4 | 4.4 % | 1.62 |
| in-process click runner | `CliRunner\|\.invoke\(\s*cli` | 0 | 0 | 0 | 0 | 0 | |

The markers overlap heavily. `test_x001_conformance.py` alone (447 s) matches real-tree, real-library and network,
which is why those rows' shares are inflated. The whole-suite average is 0.98 s/test.

- **Since 2026-11-26** (the post-DN-062 growth), 96 test files and 726 test functions were added. Of those,
  40 files / 346 functions use `fixture_graph`, 21 / 187 start a child process, 16 / 203 scaffold a graph, 10 / 67
  SIGKILL, 7 / 104 make a scratch git repo, 3 / 25 nest pytest, and none loads the encoder.

**Markers predict seconds poorly.** Across the 192 files present in the JUnit, the Spearman correlation between a
file's count of heavy-marker kinds (11 kinds) and its seconds is **0.36**. The ten files with the most marker kinds
carry 9.9 % of the seconds. Files with no heavy marker at all carry 24.9 %. The seconds-heavy files are heavy for
reasons a regex sees only partly: a 291 MB export, an encoder load, or an O(n²) replay.

### 2.3 What the heaviest files build before they assert

The first eleven rows are the top files by marker kinds; the last five are the top files by seconds (JUnit s from
SQ-141, contended).

| file | marker kinds | JUnit s (tests) | builds before asserting |
|---|---:|---|---|
| `tests/test_sq010_kit_pass.py` | 6 | 34.8 (10) | `_tiny_kit` (scratch git repo, `:67`), then `kitpass.record_pass` (clone per run, nested pytest of a toy suite). The SIGKILL test runs `python -m squiddy.kitpass` in a child with 3 s sleeps (14.0 s). The admission test runs a full `cli extract` on the fixture graph (11.2 s). |
| `tests/test_sq010_disk_budget.py` | 6 | 13.6 (15) | tiny kit + `record_pass` up to the free-space check or through 2 runs; 2 nested pytest sessions for the basetemp plugin; SIGTERM/SIGKILL children |
| `tests/test_sq140_side_by_side.py` | 6 | 55.1 (11) | tiny kit; 2 full `record_pass` (6 nested pytest runs); up to 40 commits × 3 `--collect-only` children; a SIGKILL child with 20 s sleeps; progress polling |
| `tests/test_sq095_parse_text.py` | 6 | 6.7 (12) | "world" (fixture graph, intake, scope, control, network stub); `fy.run` write→parse twice; `git archive` unpack; a SIGKILL child |
| `tests/test_sq050r_wide_bucket_bulk.py` | 5 | 28.6 (37) | fixture graph + MockClient `extract_document`; `extract --all` end to end twice (13.3 s); `pilot_gate` over a rater population; `init.write_graph` scaffold; 3 SIGKILL children |
| `tests/test_s016_index.py` | 5 | 3.3 (13) | fixture graph + `make_index_graph` + `index.build` with a stub encoder; a SIGKILL child |
| `tests/test_m002_layers.py` | 5 | 14.0 (19) | "world" + `fy.run` of single nodes or the concepts→release tail (4.0 s); acquire node twice (4.3 s); SIGKILL children |
| `tests/test_sq010_repin.py` | 5 | 36.7 (10) | `pinned` fixture (`:37`: fixture graph, three `write.read_stage`, tiny kit, ledger row). Each `repin()` starts a `python -m squiddy.cli schema` child (`squiddy/repin.py:251`) and re-gates every document (`:160-192`). |
| `tests/test_sq020r_posture.py` | 5 | 7.2 (29) | mostly nothing (pure posture functions); fixture graph + `acquire._fetch_text` with stub hosts; the M-10 SIGKILL test (5.6 s, 3 children, 6 PDFs) |
| `tests/test_x002_egress_policy.py` | 4 | 4.1 (17) | `python -c` children for import-order checks; an AST scan of every `.py`; a local HTTP upstream + `Forwarder` + sandboxed child |
| `tests/test_init.py` | 4 | 39.8 (56) | `init.write_graph` scaffolds per test (38 call sites); one `gen` subprocess (`:64`) |
| `tests/test_x001_conformance.py` | 1 | 446.9 (96) | module fixtures `cf.make_ctx(None)` and `cf.make_ctx("graphs/library")` (`:61-68`); `ctx.export()` (`squiddy/conformance.py:84-96`) reads `graphs/library/exports/library_graph.json` (291 MB, gitignored) or, **in a clean clone such as every kit pass, replays the tracked library ledger (66 files, 773 MB)** through `project.build_graph`; most plants then `copy.deepcopy` the export (`:303`, `:1154`, `:2515`) |
| `tests/egress/test_egress_tier.py` | 3 | 436.3 (13) | one child per entry point under the closed network + witness (`harness.py:77-83`). Module fixture `indexed` (`:68-83`) runs `python -m squiddy.index build` with the **real pinned encoder**. Each encoder tool child imports torch and sentence-transformers and loads the 768-d model (about 8 loads). |
| `tests/test_sq102_extraction_record.py` | 0 | 188.4 (10) | fixture graph → `write.read_stage` → MockClient `extract_document` → `write.commit_stage` (LinkML classes + projection). This is a small real pipeline per test, about 0.5 s each, plus one 183.5 s outlier. |
| `tests/test_sq086r_cost_one_rule.py` | 3 | 154.8 (43) | five replays of hazbrief's recorded runs (`tests/fixtures/hb29/*.json`, hb24 = 8,076 calls) through `spend.declare/reserve/settle` on an in-memory ledger (`:84-163`). `reserve` re-parses `spend.yaml` on every call (`squiddy/spend.py:951`, `cfg = cfg or config()`) and rescans the growing record list, so a replay is O(n²). |
| `tests/test_f001_runs.py` | 4 | 131.6 (14) | "world" + 1-3 `fy.run` factory runs (catalog→publish, MockClient, HTTP stub 404). A run costs about 8-12 s even scoped to one node; the kill tests use 3-4 child runs each plus a reference run. |

Other files read: `test_sq092_lock.py` (`record_pass` on a tiny kit with a fixture lock),
`test_private_basetemp_root.py` and `test_sq142_session_guard.py` (nested `python -m pytest` over planted toy sessions;
cheap by design), `test_sq167_kit_pass_pins_its_environment.py` (scratch env-package git repo + `record_pass`),
`test_sq168_end_admission.py` (fixture graph + `cli.main admission end`, `subprocess.run` patched),
`test_sq005_mesh.py` and `test_sq001_kit.py` (library-shaped fixture graph regenerated by `squiddy schema`, then
`fy.run` of single nodes), `test_acq001_text_routes.py` (`fy.run` to `routes` + `cf.make_ctx`), and
`test_sq199_killed_run_reaches_the_cost_ledger.py` (SIGKILL children over a fixture graph).
`test_pa001_zero_model_calls.py` is now 78 lines: its nested run went with DN-062 (`:9-14`), and it keeps one planted
nested session (`:63`).

## 3. Job 3: classification, ten heaviest-looking files by marker

**This ranking is by markers, not seconds.** These ten files are 204.1 s of the SQ-141 run's 2,800.7 s (7.3 %). The
seconds are SQ-141's (contended, `958cc89d`). Classes follow `docs/evidence/sel183/classification_launch.md`:
**R1** the rule is already in an effect-free function; **R2** the rule is inside an effectful function and needs
extracting; **W** wiring or end-to-end; **W-adapter** one adapter's real behaviour.

### 3.1 Counts per file

| file | tests | JUnit s | R1 | R2 | W | W-adapter |
|---|---:|---:|---:|---:|---:|---:|
| `test_sq010_kit_pass.py` | 10 | 34.8 | 1 | 4 | 5 | 0 |
| `test_sq010_disk_budget.py` | 15 | 13.6 | 4 | 3 | 6 | 2 |
| `test_sq140_side_by_side.py` | 11 | 55.1 | 3 | 3 | 4 | 1 |
| `test_sq095_parse_text.py` | 12 | 6.7 | 2 | 6 | 4 | 0 |
| `test_sq050r_wide_bucket_bulk.py` | 37 | 28.6 | 11 (0.9 s) | 17 (9.0 s) | 7 (18.6 s) | 2 (0.1 s) |
| `test_s016_index.py` | 13 | 3.3 | 3 (0.4 s) | 7 (0.7 s) | 3 (2.2 s) | 0 |
| `test_m002_layers.py` | 19 | 14.0 | 6 (0.7 s) | 10 (10.6 s) | 3 (2.7 s) | 0 |
| `test_sq010_repin.py` | 10 | 36.7 | 0 | 9 (about 26 s) | 1 (10.7 s) | 0 |
| `test_sq020r_posture.py` | 25 fns / 29 tests | 7.2 | 19 (1.0 s) | 4 (0.5 s) | 2 (5.7 s) | 0 |
| `test_x002_egress_policy.py` | 16 fns / 17 tests | 4.1 | 5 (1.5 s) | 2 (0.1 s) | 6 (1.3 s) | 3 (1.1 s) |
| **total** | **168 fns** | **204.1** | **54** | **65** | **41** | **8** |

The R2 tests are where the general-fixture pattern lives in these files: one branch checked by driving the
machine. Rule locations (file:lines in `squiddy/`):

- **kitpass** (`test_sq010_kit_pass`, `_disk_budget`, `test_sq140`): `pass_for` `kitpass.py:549-558` (commit-or-tree
  match); free-space check `:1451-1459` and `disk_need` `:322-336`; `memory_width` `:379-391` (the arithmetic at
  `:385-389` is pure); width→threads `:1442-1449`, `:1569`; work-tree refusal `:1403-1407`; dirty-package rule
  `:1709-1715`. Example: `test_a_later_commit_with_the_same_package_tree…` runs a whole `record_pass` only to plant a
  ledger row, where `kitpass.record` would do, as `test_sq010_repin.py:45` already does.
- **repin**: refusal `repin.py:271-274`; `_kit_is` `:213-220`; the outcome/action cascade `:170-192`, `:283-307`,
  `:324-347`; `graph_is_clean` `:223-239`. Nine tests each pay for the `pinned` fixture, a schema subprocess and a
  per-document re-gate, at 0.7-5 s each.
- **factory nodes** (`test_m002_layers`, `test_sq095_parse_text`): `decide` `factory.py:3578-3605`, whose first lines
  `:3584-3598` are pure until `ops.items` reads files; `Acquire.completed` `:1582`; `Catalog` `:578`; `Parse._cut`
  `:1950-1972`; `ParseText.completed` `:2250-2288`. `test_closed_concepts_valve_does_not_skip_release` (4.0 s) runs the
  concepts→release tail to check the skipped-upstream branch.
- **sq050r**: `spend.declare` basis `spend.py:487-606`, via `pilot_gate`, about 4.1 s; `init.check`
  `init.py:1669-1770`, via a full `write_graph`, about 3.9 s; `extract_bulk.py:422-537`, where the FakeOps seam
  already exists, so those are cheap.

The W tests are mostly the doctrine §15.8 SIGKILL-and-resume tests (11 of the 41, in every file but x002) and
record-pass behaviour that needs real children: serial against side-by-side, the order-dependent pair, live
progress. They need the machine by construction.

### 3.2 For contrast: the five files that hold the seconds (classified by the third reader)

| file | JUnit s | R1 | R2 | W | W-adapter | where the seconds are |
|---|---:|---|---|---|---|---|
| `test_x001_conformance.py` | 446.9 | 17 fns (incl. 3 mixed param sets) ≈ 415 s | 2 params (13.3 + 3.7 s) | 1 fn + 2 params ≈ 13 s | 0 | graph gates are pure functions over a loaded export (e.g. `conformance.py:283`, `:1124`, `:2489`); the cost is the library export (291 MB, or a 773 MB ledger replay in a clone) plus a deepcopy per plant, and a whole-source AST scan (`calls_through_the_layer`, 79.4 s) |
| `egress/test_egress_tier.py` | 436.3 | 0 | 0 | 8 fns (13 tests) | 0 | about 8 real encoder loads, one per child, under the closed network; deliberate end to end |
| `test_sq102_extraction_record.py` | 188.4 | 0 | 9 | 0 | 1 | one 183.5 s outlier; otherwise about 5 s of small real pipelines |
| `test_sq086r_cost_one_rule.py` | 154.8 | 19 fns ≈ 148 s | 15 fns ≈ 3.6 s | 2 fns ≈ 2.3 s | 0 | the rule `spend.rate_band` (`:893`) is pure, but is driven through `reserve` 8,076 times, O(n²) (`:951` re-reads config per call); the same rule called directly at cadence costs 0.1 s (`:416-466`) |
| `test_f001_runs.py` | 131.6 | 1 (8.1 s) | 7 (about 46 s) | 6 (about 78 s) | 0 | `fy.run` of the whole factory per test. Three of the single-rule checks (valve skip, ceiling stop, incident) are already covered at 0.01-0.4 s by x001 items 22, 23 and 25. |

## 4. Job 4: does squiddy have the anti-pattern?

**Partly, and its seconds are mostly elsewhere.**

**Where the pattern is.** Squiddy has pockets of the AD-041 pattern: narrow tests that run the whole factory, the
whole record-pass or a whole repin to check one branch.

- `test_f001_runs.py` R2 tests: about 46 s of 132.
- `test_sq010_repin.py`: about 26 s of 37.
- `test_m002_layers.py`: 10.6 s of 14.
- `test_sq010_kit_pass` and `_disk_budget` R2 tests: about 16 s.
- `test_sq050r_wide_bucket_bulk`: about 8 s.

That is on the order of 100-110 s of the 2,800 s contended run, about 4 %. The fixture behind most of it is `fy.run`
(50 files, 581 test functions, 253 call sites). A factory run costs a floor of about 8-12 s even when scoped to one
node (f001 reading; one profile would confirm it). The pattern is also growing: 40 of the 96 files added since
2026-11-26 use `fixture_graph`, and 21 start children.

**How far along the remedy already is.** Further than seldon's dispatcher was. The conformance gates are already
pure functions over a `Ctx` with `planted(...)` overrides, and x001 items 22, 23 and 25 already check, in
milliseconds, three rules that f001 re-checks end to end. In the ten marker-heavy files, 54 of 168 functions are
already R1. Only 65 are R2, and most of those cost under 0.5 s each.

**The first seam, if one is cut.** `factory.decide` (`squiddy/factory.py:3578-3605`), split into a pure node-state
function of (requires, skipped-by-valve set, applicable verdict, valve state, done/pending) with the `ops.items` and
`completed` reads outside it. That turns the m002 valve and tail tests and the "already complete" halves of the
resolve, acquire and catalog tests into node-table checks. Next would be a pure `record_pass` planner (runs to do,
width, disk need or stop verdict) from `kitpass.py:1416-1459`, and the repin action cascade from
`repin.py:283-347`.

**What the slow part is instead:**

1. **Host contention, on memory-heavy tests.** The same collected count runs 1.2-1.55 times slower or faster
   pass to pass. The whole uncontended-to-contended ratio is 1.54, but 3.0-3.4 for the export- and encoder-loading
   tests, on a host SQ-140 measured with 18.5 GB wired and 15-24 GB swapped. The ledger's +47-63 % in s/test since
   2026-11-28 cannot be separated from this without a per-test record after 2026-11-15.
2. **Deliberate real-data and real-model tiers.**
   - x001's library gates rebuild or load the real library graph: 773 MB of tracked ledger in the kit pass's clean
     clone, then deepcopies. This is R1 work with data-volume cost; the cheap fixes are a small synthetic export, or
     no deepcopy (`{**ex, "links": …}`).
   - The egress tier loads the real encoder about 8 times. This is W by design (X-002, INC-001); one child for all
     five tools would cut it to one load, at some cost to isolation.
3. **Pure computation made quadratic.** The sq086r replays call `reserve` per recorded call, re-reading config and
   rescanning the ledger (`spend.py:951`, `:970-1093`).
4. **The gate's shape.** The gate runs the whole suite serially in a clone (DN-060 R-254 keeps `max_overlapping_runs: 1`
   because side-by-side runs swapped the host). Test selection was measured and rejected (SQ-141 C.3: unsafe on this
   history, and the median task still ran 68 % of the seconds). The largest single structural cost, PA-001's nested
   re-run (41 % of a run), was already removed by DN-062 on 2026-11-15.

Forcing the AD-041 seam onto squiddy would address about 4 % of its time. The larger, cheaper levers are in test
data volume (x001), encoder loads (egress), the O(n²) replay (sq086r), and a fresh per-test record taken on a quiet
host: the newest one predates 829 of the current tests.

## 5. Spot-checks of the readers' claims

- `graphs/library/exports/library_graph.json` is 291,027,003 bytes and gitignored (`graphs/library/.gitignore:14`
  `exports/*.json`). The tracked library ledger is 66 files and 772,779,836 bytes (`git ls-files`).
  `Ctx.export()` falls back to a ledger replay when the export is absent (`squiddy/conformance.py:84-96`).
- `spend.reserve` begins `cfg = cfg or config()` (`squiddy/spend.py:951`).
- SQ-141's plain run executed in a clone (`~/.cache/squiddy/sq141/full_plain/squiddy`;
  `docs/evidence/sq141/plain_run_command.json`), so its x001 seconds include the ledger replay a kit pass pays.
