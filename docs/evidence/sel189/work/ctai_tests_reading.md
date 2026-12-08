# SEL-189: the book's (critical-thinking-ai) costliest tests, read

**Date:** 2026-12-08. **By:** a SEL-189 reader session. It read source and git only and ran no test.
**Seconds:** "gate s" comes from the CTAI-089 whole-suite gate JUnit
(`critical-thinking-ai/logs/dispatch/2026-12-06_CTAI-089_…gate.20261206T170302Z-83a5058b.p41332.junit.xml`). Per-file
totals come from `docs/evidence/sel189/data/critical-thinking-ai_junit_profile.json`: 1,519 test-seconds, 1,010
tests, 91 files. The gate runs with several workers, so these are loaded-machine seconds. **File paths** below are
relative to the book's root unless they say otherwise. The book has no `tests/conftest.py`. Its one shared test helper
is `tests/script_isolation.py`, an autouse fixture that sets aside every module loaded from `scripts/` and restores
`sys.path`. It costs nothing measurable and builds nothing.

The ownership table for all 95 files under `tests/` is in `ctai_tests_ownership.csv`, next to this file. The top 20
rows were classed by this session. The other 75 were classed by four reader subagents to the same definitions and
then merged; each row has its reason. The table's class totals:

| class | files (of which test files in the JUnit) | lines | gate seconds | share of seconds |
|---|---:|---:|---:|---:|
| machinery | 52 (51) | 10,848 | 763.9 | 50.3 % |
| product | 11 (11) | 1,230 | 360.5 | 23.7 % |
| inspection | 9 (6) | 1,000 | 221.4 | 14.6 % |
| residue | 23 (23) | 4,142 | 173.2 | 11.4 % |
| total | 95 (91) | 17,220 | 1,519.0 | |

Four of the 95 files are not test files: `tests/script_isolation.py` (machinery), `tests/sys_path_insert_baseline.txt`,
`tests/module_global_handover_baseline.txt` and `tests/review_exclude_pins.yaml` (the last three inspection: ratchet
data read by a lint test). Many files mix classes; a file is classed by most of its tests, and its reason names the
mix. The seconds follow the file's class, not each test's. In particular, 289 of the 360.5 "product" seconds (80 %) are the W
generator-check children in `test_ctai057`, `test_ctai065` and `test_ctai066` (Job 3).

## Job 2: what the costliest 20 files build before they assert

The suite uses no database, no network, no git scratch repository (only one file in the suite has one:
`test_review001f2_one_off_scripts.py`, 3.0 s, outside the top 20) and no kit pass. Six kinds of heavy fixture account for
99 % of the top 20's seconds. All six are reads of the real tree or child processes that read it:

| # | file | gate s | tests | what it builds before it asserts |
|---:|---|---:|---:|---|
| 1 | `tests/test_ctai014.py` | 153.6 | 4 | **In-process ledger replay** in `_prepare` (`common14.graph_state()`, `tests/test_ctai014.py:27`), then a **SIGKILL harness**: three child runs of `scripts/ctai014/links.py pilot` (`:49-53`). Each child replays the ledger again (`links.py:102`) and calls squiddy's MockClient with a 0.05 s sleep per unit (`CTAI014_MOCK_SLEEP_S`, `:46`). The output dir is tmp_path. |
| 2 | `tests/test_ctai066.py` | 132.7 | 11 | **Generator check children**: CTAI-015 `evidence.py`/`page.py --check`, CTAI-057 and CTAI-065 `run.py check` (`:119-125`), and its own `run.py check` (`:128-133`). Each child replays the ledger through `common15.Graph` (`scripts/ctai057/run.py:451`, `scripts/ctai015/common15.py:82`). In process it reads only real tracked YAML/JSON. |
| 3 | `tests/test_review010f1.py` | 123.6 | 20 | **Generator check children**: four (`:168-173`), the same generators as #2 and #4. Also one CLI child of `scripts/ctai064/spot_check.py` over a tmp export (`:112-117`), plus the committed chapter pages. |
| 4 | `tests/test_ctai065.py` | 101.5 | 13 | **Generator check children**: four (`:118-131`). |
| 5 | `tests/test_review009f1.py` | 82.6 | 23 | **Generator check children**: seven `plan` children over finished tasks' real checkpoints and manifest (`:132-139`), and five report `--check` children (`:142-146`; `scripts/ctai050/report.py` replays the ledger). F-03 builds **scratch checkouts as plain tmp_path directories** (copied `config.yaml`, a synthetic ledger and exports, `:171-185`) with no git. |
| 6 | `tests/test_review009f2.py` | 68.3 | 5 | **In-process ledger replay**: `ev15.build` constructs `common15.Graph` (`:79-94`, `:97-111`), several builds per test. A module fixture `rep.data()` reads CTAI-062's real records (`:115-122`). |
| 7 | `tests/test_ctai029.py` | 63.6 | 6 | **Real manifest parse**: the 4.75 MB `graphs/critical-thinking-evidence/corpus/manifest.yaml` is parsed three times in the selection test (`:131`, `:148`, and `scripts/ctai029/search.py:291 known_ids`). There is also a **SIGKILL harness**: three children of `search.py` with `CTAI029_FAKE_SLEEP_S=0.05` (`:43-69`). |
| 8 | `tests/test_ctai057.py` | 58.3 | 9 | **Generator check children**: three (`:98-109`). |
| 9 | `tests/test_review003f1_ctai009.py` | 50.5 | 31 | **Real manifest parse** through `common.manifest()` (`scripts/ctai009/common.py:116-117`), at `:185`, `:198`, `quality_page.py:89` and `edges.py:75`. It also copies the tracked CTAI-009 records into tmp (`evid`, `:152-163`), starts one **local `http.server` thread** (`:415-426`), and runs a Fetcher on a tmp cache with fake calls. |
| 10 | `tests/test_ctai030.py` | 50.1 | 3 | **SIGKILL harness**: three children of `scripts/ctai030/pilot30.py first` with a 0.05 s mock (`:28-36`). The children import `links`, which replays the ledger. It reads the real `docs/evidence/ctai030/draw.json`. |
| 11 | `tests/test_ctai034.py` | 48.9 | 4 | The same harness as #10 on `pilot34.py` (`:42-46`). It adds two `python -c` children (`:25-29`) that keep `common34`'s rebinding out of the test process. |
| 12 | `tests/test_ctai047.py` | 47.9 | 9 | **SIGKILL harness** on `routes.py` over a stand-in manifest in tmp, with `--fake-sleep-s 0.03` (`:115-184`). Two **generator check children** (`:93-102`; `report.py --check` alone takes 24.7 s). |
| 13 | `tests/test_review002f1_scope_search_seeds_and_entries.py` | 38.6 | 34 | **Real manifest parse**, once per test that calls `_manifest()` (`:40-41`). CTAI-007's licence report is generated in process (`:65-68`). |
| 14 | `tests/test_review002f1r_jasa_item_retired_and_released.py` | 36.5 | 5 | **Real manifest parse** in four of its five tests (`:27-28`). It also reads the **primary checkout's served export** through `served_release.carries(primary)` (`:57-69`). |
| 15 | `tests/test_ctai067.py` | 35.0 | 7 | **Real manifest parse** (`:81`, `:105`), three **generator check children** (`:112-117`), and a **SIGKILL harness** on a tmp manifest (`:128-160`). |
| 16 | `tests/test_ctai062.py` | 34.8 | 7 | **Real manifest parse** (`:79`) and squiddy's `load_manifest` (`:91-92`). Two **generator check children** (`:95-108`). Two **SIGKILL harnesses** (`:111-161`). |
| 17 | `tests/test_ctai022.py` | 29.1 | 4 | **Real graph tree hash**: sha256 of every file under `graphs/critical-thinking-evidence`, taken twice (`_tree_digest`, `:37-56`), around a probe child. Its interpreter is the hardcoded `/Users/brock/GitHub/squiddy/.venv/bin/python` (`:17`). Three children of retired scripts. |
| 18 | `tests/test_ctai052.py` | 22.0 | 10 | Two **SIGKILL harnesses** (`:176-229`) and two **generator check children** (`:161-165`). |
| 19 | `tests/test_ctai072.py` | 21.9 | 5 | **Real manifest parse** in three tests (`:29-30`). |
| 20 | `tests/test_ctai009.py` | 21.3 | 9 | A **SIGKILL harness** on a driver written to tmp (`:18-76`, fake sleep 0.3 s), a **local `http.server`** (`:79-107`), and three **generator check children** (`:163-168`; the data-dictionary check replays the ledger, 13.5 s). |

### Where the top 20's seconds go (each test over 1 s attributed to the fixture that dominates it, by reading)

| dominant fixture | tests | files | seconds | share of top-20 seconds |
|---|---:|---:|---:|---:|
| generator check child (a `--check`/`check`/`plan` child that, for the W7 drivers, replays the ledger) | 24 | 10 | 571.6 | 46.8 % |
| SIGKILL resume harness (two or three children of the loop, fake-sleep mocks) | 12 | 9 | 332.8 | 27.3 % |
| real manifest parse (4.75 MB YAML, pure-Python `yaml.safe_load`) | 20 | 7 | 190.6 | 15.6 % |
| in-process ledger replay (`common15.Graph`, `graph_state`) | 2 | 1 | 60.8 | 5.0 % |
| real graph tree hash | 1 | 1 | 28.9 | 2.4 % |
| real tracked records (module fixture, in-process report generation) | 4 | 2 | 18.4 | 1.5 % |
| primary checkout's served export | 1 | 1 | 5.3 | 0.4 % |
| tests under 1 s | | | 12.3 | 1.0 % |
| **top-20 total** | | 20 | 1,220.7 | 100 % (80 % of the suite's 1,519) |

Under the first two rows sits one cost: the **ledger replay**. That is `squiddy.project.load_projection` over the
tracked `graphs/critical-thinking-evidence/ledger/` (55 MB), checked against the served release's counts
(`scripts/ctai009/common.py:192-205`). Every W7 generator check and every judge kill test pays it once per child. The
same generators are re-checked from several files:

- CTAI-015's `evidence.py`/`page.py --check` runs from `test_ctai057.py`, `test_ctai065.py`, `test_ctai066.py` and
  `test_review010f1.py`.
- CTAI-057's `run.py check` runs from the same four files.
- CTAI-065's runs from three (`test_ctai065.py`, `test_ctai066.py`, `test_review010f1.py`).
- CTAI-066's runs from two (`test_ctai066.py`, `test_review010f1.py`).

So one gate replays the ledger about 13 times for those four generators alone.

### Regexes for each heavy-fixture kind (for counting files in the suite and in git history)

Apply each regex with `re.M` to the whole source text of a test file. The counts below are files in today's `tests/`
(91 test files) and their JUnit seconds. They were measured by the script these regexes came from (run on
2026-12-08; it is kept at `docs/evidence/sel189/tools/readers/fixtures.py`).

| kind | regex (Python) | files | seconds | helper names that indicate it |
|---|---|---:|---:|---|
| in-process ledger replay (lower bound) | `graph_state\(\|load_projection\(\|\b(?:c\|common15\|ev\.c\|run\.c)\.Graph\(\|\bev15\.build\(\|\bev\.build\(` | 5 | 260.9 | `scripts/ctai009/common.py graph_state`; `scripts/ctai015/common15.py Graph`; `scripts/ctai014/common14.py` (re-exports `graph_state`); squiddy `project.load_projection` |
| ledger replay, direct or through a script that replays (upper bound) | the regex above, plus `\|scripts/ctai0(?:09/(?:defects\|dictionary\|concepts\|report)\|14/(?:links\|quality_page\|replication_report\|release_report\|concepts)\|15/(?:page\|evidence\|candidates\|outline\|targeted_read)\|30/pilot30\|34/pilot34\|39/quality_page39\|50/report\|56/candidates\|57/run\|65/run\|66/run)\.py\|\bcommon1[45]\b\|^\s*import links\b` | 27 | 1,045.0 | those modules; the script list comes from a grep of `scripts/` at HEAD for `graph_state()\|c.Graph(\|common15\|load_projection`, so for older commits it is approximate. It over-counts a file that imports such a script without calling the replaying function (`test_ctai029.py`, `test_ctai072.py`) |
| generator check child | `["']--check["']\|,\s*["'](?:check\|plan)["']\s*[\],)]`, counted only when the file also matches the child-process regex | 24 | 760.4 | per-task `scripts/ctaiNNN/{run,report,candidates,page,evidence,first_pages,routes}.py` with a `check` or `--check` step |
| SIGKILL resume harness | `SIGKILL` | 27 | 658.1 | the book has no shared helper; each file has its own `_kill_and_resume`, `_pilot(wait=False)`, `_first`, `_run` |
| fake-sleep loop (wall time inside the harness) | `MOCK_SLEEP_S\|FAKE_SLEEP_S\|--fake-sleep` | 21 | 619.3 | `CTAI014_MOCK_SLEEP_S` (squiddy `model_client.MockClient`), `CTAI009_FAKE_SLEEP_S`, `CTAI029_FAKE_SLEEP_S`, `--fake-sleep-s` |
| any child process | `subprocess\.(?:run\|Popen\|check_output\|check_call\|call)\(` | 50 | 1,220.1 | |
| real manifest parse | `corpus/manifest\.yaml\|\bcommon\.manifest\(\)\|ROOT\s*/\s*c(?:fg)?\[["']manifest["']\]\|load_manifest\(\|\bMANIFEST\b` | 26 | 373.8 | `scripts/ctai009/common.py manifest`; `scripts/ctai011/common.py manifest`; squiddy `manifest.load_manifest`; per-file `_manifest()` |
| real graph tree walk or hash | `_tree_digest\(\|GRAPH\s*\)?\.rglob\(` | 1 | 29.1 | |
| primary checkout's served export | `primary_checkout\(\|served_exports\(\|SR\.carries\(\|served_release\.carries\|home_ledger\(` | 9 | 151.4 | `scripts/repo_paths.py primary_checkout`; `scripts/served_release.py`; `scripts/ctai009/common.py served_exports` |
| local HTTP server | `http\.server\|HTTPServer\(` | 7 | 113.5 | |
| kit CLI or the kit's venv | `squiddy/\.venv/bin/python\|["']-m["']\s*,\s*["']squiddy\|["']squiddy["']\s*,\s*["'](?:admit\|extract\|export\|release\|manifest)` | 7 | 93.1 | |
| scratch git repository | `["']git["']\s*,\s*["'](?:init\|commit\|worktree\|clone)\|git init` | 1 | 3.0 | |
| real network / database | `urllib\.request\.urlopen\(\|requests\.(?:get\|post)\(\|httpx\.` / `neo4j\|psycopg\|sqlite3\.connect` | 0 / 0 | 0 | |

(`\|` in the table is a literal `|` in the regex.) The kinds overlap: a SIGKILL harness is also a child process, and
a W7 check child is also a ledger replay. Sum the seconds within one kind only.


## Job 3: the costliest 10 files, test by test

The classes follow SEL-183 (`docs/evidence/sel183/classification_launch.md`):

- **R1**: the rule is already a pure function (named).
- **R2**: the rule sits inside an effectful function or script (file and lines named). Here "effectful" almost always
  means it reads a tracked file by a config path.
- **W**: the claim is about the composition, such as a child process over the real tree or a kill and resume.

SEL-183's **W-adapter** label is kept: one adapter's real behaviour. This file adds one sub-label, **W-data**: the
test runs no rule of its own and asserts a fact about the tracked tree. Examples are config equality, a committed page
containing a string, or a check function run over the real data and expected to return `[]`. W-data is the
inspection the ownership table names, and it is counted apart so its seconds are visible.

A test that asserts several things is classed by the claim its name states. A test that checks a rule over the real
data and then over a mutated copy is R1 or R2 (the negative half is what tests the rule). Parametrized tests are one
row with `[xN]` and their seconds summed.

### Counts and seconds by class (gate seconds)

| file | tests | R1 n / s | R2 n / s | W n / s | W-data n / s | W-adapter n / s |
|---|---:|---:|---:|---:|---:|---:|
| `tests/test_ctai014.py` | 4 | 3 / 0.01 | 0 / 0 | 1 / 153.58 | 0 / 0 | 0 / 0 |
| `tests/test_ctai066.py` | 11 | 0 / 0 | 2 / 0.54 | 2 / 131.32 | 7 / 0.89 | 0 / 0 |
| `tests/test_review010f1.py` | 20 | 2 / 0.26 | 3 / 0.82 | 4 / 121.44 | 11 / 1.06 | 0 / 0 |
| `tests/test_ctai065.py` | 13 | 1 / 0.00 | 3 / 0.79 | 2 / 99.99 | 7 / 0.68 | 0 / 0 |
| `tests/test_review009f1.py` | 23 | 7 / 0.19 | 4 / 0.44 | 12 / 81.99 | 0 / 0 | 0 / 0 |
| `tests/test_review009f2.py` | 5 | 2 / 7.50 | 2 / 60.77 | 0 / 0 | 1 / 0.01 | 0 / 0 |
| `tests/test_ctai029.py` | 6 | 3 / 0.02 | 2 / 36.92 | 1 / 26.64 | 0 / 0 | 0 / 0 |
| `tests/test_ctai057.py` | 9 | 0 / 0 | 2 / 0.20 | 2 / 57.71 | 5 / 0.35 | 0 / 0 |
| `tests/test_review003f1_ctai009.py` | 31 | 15 / 22.33 | 11 / 27.51 | 0 / 0 | 4 / 0.09 | 1 / 0.53 |
| `tests/test_ctai030.py` | 3 | 1 / 0.01 | 0 / 0 | 1 / 50.03 | 1 / 0.03 | 0 / 0 |
| **total** | 125 | 34 / 30.31 | 29 / 127.99 | 25 / 722.70 | 36 / 3.10 | 1 / 0.53 |
| share of seconds | | 3.4 % | 14.5 % | 81.7 % | 0.4 % | 0.1 % |


**What the counts show.** W tests are 25 of the 125 tests and 82 % of the top 10's seconds. All 25 are child
processes: 18 generator or plan checks over the real tree and 7 SIGKILL kill-and-resume runs. In the costliest
generator checks the time is the ledger replay inside the child, not the claim being tested. R1 tests are already
cheap (30 s, of which 22 s is the real manifest passed as an argument in `test_review003f1_ctai009.py` F-04 and F-13).
R2 holds 128 s, nearly all of it in two places:

- `test_review009f2.py`'s two F-04 tests (60.8 s) build a full `common15.Graph` replay to check one membership rule of
  `refused_claims` inside `scripts/ctai015/evidence.py:203-321 build`.
- `test_ctai029.py`'s selection test (36.9 s) parses the real manifest three times to test `select`.

Extracting `refused_claims` membership and `select` over passed-in documents would move about 98 s to R1.

The W-data tests are 36 tests but 3 s: they are cheap inspections of the book's data. The cost is in the W check
children, which re-run, file after file, the same generators the earlier task's own test already runs. The kill tests
(`test_ctai014.py`, `test_ctai030.py`, `test_ctai034.py`, and in files 11 to 20 `test_ctai047.py`, `test_ctai052.py`,
`test_ctai062.py`, `test_ctai067.py`, `test_ctai009.py`) are one section 15.8 form copied per driver. squiddy already
carries that form for its own loops (`squiddy/squiddy/kitpass.py`, `calls.py`, `extract.py`) and its MockClient
(`squiddy/squiddy/model_client.py`).

### Per-test tables

### `tests/test_ctai014.py` (4 tests, 153.58 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_a_killed_judge_pass_resumes_to_the_same_result_with_no_unit_asked_twice` | 153.58 | W | the pass: `links.py pilot` killed by SIGKILL and resumed in a child (tests/test_ctai014.py:66-98) | section 15.8 asks for a real kill; cost is the real-ledger replay in `_prepare` (:27, `common14.graph_state`) and in each of three child runs, plus 0.05 s mock sleeps |
| `test_kappa_is_cohens` | 0.00 | R1 | `scripts/ctai014/links.py:480-490 kappa` |  |
| `test_the_pilot_sample_is_stratified_and_seeded` | 0.00 | R1 | `scripts/ctai014/links.py:157-186 pilot_sample` |  |
| `test_the_rds_reader_decodes_a_frame` | 0.00 | R1 | `scripts/ctai014/rds.py:310-323 read_frame` (reads only the path it is given) |  |

### `tests/test_ctai066.py` (11 tests, 132.74 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_the_rule_and_the_search_settings_are_ctai015s_unchanged` | 0.03 | W-data | config equality in the test (:49-56) |  |
| `test_points_reuse_by_reference_and_never_copy` | 0.29 | W-data | `scripts/ctai066/run.py:73-99 check_reuse_rated` over the real records | asserts the book's point ids (:62) |
| `test_a_reuse_from_a_record_that_does_not_rate_it_is_refused` | 0.39 | R2 | `scripts/ctai066/run.py:73-99 check_reuse_rated` (reads the rated records through `rated_elsewhere` :68-72) | becomes `reuse_errors(pts, rated) -> list` |
| `test_every_cited_range_is_pinned_and_current` | 0.02 | W-data | `scripts/ctai057/run.py:111-125 check_pins` over the real tree |  |
| `test_every_candidate_has_exactly_one_verdict_with_a_reason` | 0.30 | W-data | `scripts/ctai057/run.py:238-262 check_screen` over the real screen |  |
| `test_an_unread_candidate_is_refused` | 0.15 | R2 | `scripts/ctai057/run.py:238-262 check_screen` (reads screen.yaml at :241) | becomes `screen_errors(screen, pts, cands)` |
| `test_the_screen_is_the_reading_records_projection` | 0.11 | W-data | `scripts/ctai057/run.py:196-235 build_screen` output equals the committed file |  |
| `test_reused_points_show_the_rating_their_record_gives` | 0.12 | W-data | committed pages against the records (:101-109) |  |
| `test_the_plan_carries_the_amendment_row_and_still_checks` | 0.02 | W-data | plan text (:112-116) | residue: a one-time plan row |
| `test_earlier_records_and_pages_are_untouched` | 92.54 | W | four generator `--check`/`check` children (:119-125) | re-runs CTAI-015 x2, CTAI-057 and CTAI-065 checks that their own files run; each replays the ledger |
| `test_every_generated_file_is_current_and_the_pages_load_nothing` | 38.78 | W | `scripts/ctai066/run.py check` child (:128-133) | the FORBIDDEN-resource half is a string scan in the test |

### `tests/test_review010f1.py` (20 tests, 123.58 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_f01_the_w7_drivers_read_one_list_of_rated_records` | 0.02 | W-data | configs (:51-58) |  |
| `test_f01_the_live_promise_lists_every_point_a_serving_chapter_shows` | 0.27 | W-data | `scripts/ctai065/run.py:190-210 check_promise` over the real records | point ids F01..F06, M01..M04 (:64-65) |
| `test_f01_a_record_serving_a_capability_makes_a_row_that_omits_its_points_refused` | 0.54 | R2 | `scripts/ctai065/run.py:190-210 check_promise` with `shown_by_serving_chapters` :149-168 (reads each record's files) |  |
| `test_f01_a_serves_line_that_does_not_parse_is_refused` | 0.26 | R1 | `scripts/ctai065/run.py:136-148 serves_of` | reached through check_promise |
| `test_f01_the_chapter_1_page_shows_every_promised_rating_from_its_record` | 0.62 | W-data | committed page against records |  |
| `test_f02_an_export_lacking_the_extracted_work_fails_the_spot_check` | 0.26 | R2 | `scripts/ctai064/spot_check.py:21-29 main` delegating to `scripts/ctai006/spot_check.py:51-109 main` (CLI child) |  |
| `test_f02_a_draw_shorter_than_n_fails_and_a_full_one_passes` | 0.02 | R2 | `scripts/ctai006/spot_check.py:51-109 main` (reads units, parse store, export) |  |
| `test_f03_the_rule_sentence_is_built_from_the_rule_applied` | 0.00 | R1 | `scripts/ctai015/page.py:86-101 rule_sentence` |  |
| `test_f03_every_chapter_page_names_every_status_not_counted [x7]` | 0.14 | W-data | committed pages against `rule_sentence` (7 parametrized) |  |
| `test_f03_the_three_drivers_and_ctai015s_page_share_one_rule_sentence` | 0.01 | W-data | source text scan (:160-165) |  |
| `test_every_regenerated_page_is_current [x4]` | 121.44 | W | four generator check children (:168-173; 4 parametrized) | duplicates test_ctai015/057/065/066 currency checks |

### `tests/test_ctai065.py` (13 tests, 101.47 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_the_rule_and_the_search_settings_are_ctai015s_unchanged` | 0.01 | W-data | config equality |  |
| `test_points_reuse_by_reference_and_never_copy` | 0.08 | W-data | points files |  |
| `test_every_one_of_ctai015s_27_points_is_allocated_once_by_its_own_used_by` | 0.07 | W-data | `check_allocation` over the real points |  |
| `test_a_wrong_allocation_is_refused` | 0.13 | R2 | `scripts/ctai065/run.py:169-189 check_allocation` (reads CTAI-015's points through `points15` :101-104) |  |
| `test_the_promise_lists_c1_to_c9_and_only_rated_points` | 0.54 | R2 | `scripts/ctai065/run.py:190-210 check_promise` | half W-data (real promise), half a mutated input |
| `test_every_cited_range_is_pinned_and_current` | 0.01 | W-data | `check_pins` over the real tree |  |
| `test_every_candidate_has_exactly_one_verdict_with_a_reason` | 0.42 | W-data | `check_screen` over the real screen |  |
| `test_an_unread_candidate_is_refused` | 0.13 | R2 | `scripts/ctai057/run.py:238-262 check_screen` |  |
| `test_the_screen_is_the_reading_records_projection` | 0.09 | W-data | `build_screen` equals committed file |  |
| `test_a_relabel_that_misses_fails_loud` | 0.00 | R1 | `scripts/ctai065/run.py:62-71 retitle` |  |
| `test_ctai015s_ratings_on_the_chapter_1_page_are_read_not_changed` | 0.00 | W-data | committed page |  |
| `test_chapter_1s_record_and_page_and_ctai057s_are_untouched` | 58.53 | W | three generator check children (:118-123) | duplicates test_ctai015 and test_ctai057 |
| `test_every_generated_file_is_current_and_the_pages_load_nothing` | 41.46 | W | `scripts/ctai065/run.py check` child |  |

### `tests/test_review009f1.py` (23 tests, 82.62 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_f01_a_row_keyed_with_the_old_rule_digest_is_read_under_its_identity` | 0.01 | R2 | `scripts/ctai007/fetch_free.py:501-517 rows` (reads the checkpoint); `identity` :321-326 is R1 |  |
| `test_f01_the_unit_key_does_not_change_with_the_network_rule_but_does_with_its_inputs` | 0.04 | R1 | `scripts/ctai050/fetch.py:74-78 unit_key`, `scripts/ctai007/fetch_free.py:310-320 unit_key` |  |
| `test_f01_a_finished_row_survives_a_narrowed_rule` | 0.01 | R1 | `scripts/ctai007/fetch_free.py:327-341 finished` |  |
| `test_f01_a_refusal_the_current_rule_lifts_runs_the_unit_again [x3]` | 0.03 | R1 | `fetch_free.finished` over `scripts/egress.py:180-185 lifted` (3 parametrized) |  |
| `test_f01_a_redirect_down_from_https_is_still_refused_when_the_host_is_allowed` | 0.00 | R1 | `scripts/egress.py:180-185 lifted`, `:109-134 recorded_refusals` |  |
| `test_f01_ctai052_routes_and_rows_rerun_a_lifted_refusal` | 0.11 | R1 | `scripts/ctai052/routes.py:300-313 finished`, `scripts/ctai052/rows.py:188-206 finished` |  |
| `test_f01_every_finished_fetch_and_route_task_has_nothing_to_run [x7]` | 34.60 | W | seven `plan` children over finished tasks' real checkpoints (:132-139; 7 parametrized) | an inspection of finished tasks, not of a rule |
| `test_f01_every_finished_fetch_and_route_tasks_report_is_current [x5]` | 47.39 | W | five report `--check` children (:142-146; 5 parametrized) | scripts/ctai050/report.py replays the ledger |
| `test_f03_two_releases_merged_into_one_ledger_are_both_carried_by_an_export_cut_after [x2]` | 0.39 | R2 | `scripts/served_release.py:362-388 carries` (reads ledger and exports from the scratch checkout dirs) | 2 parametrized; the scratch dirs are tmp_path files, no git |
| `test_f03_an_ancestor_standing_before_its_own_count_is_not_carried` | 0.04 | R2 | `scripts/served_release.py:362-388 carries` |  |

### `tests/test_review009f2.py` (5 tests, 68.28 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_f04_the_spliced_claims_are_recorded_once_where_the_rater_reads_them` | 0.01 | W-data | configs (:63-75) | residue: four named claim ids |
| `test_f04_ctai015s_rater_refuses_an_included_spliced_claim` | 36.50 | R2 | `scripts/ctai015/evidence.py:203-321 build` (builds `common15.Graph`, a real-ledger replay, before the refusal) | 36.5 s for a membership check of `refused_claims` |
| `test_f04_ctai057s_screen_inherits_the_refusal` | 24.27 | R2 | same `build`, through `scripts/ctai057/run.py`'s `ev15` | the inheritance half is config equality (W-data) |
| `test_f05_a_staged_copy_not_folded_onto_its_entry_is_not_reported_held` | 0.12 | R1 | `scripts/ctai062/report.py:236-293 held_md(D)` | its module fixture `rep.data()` (:48-69) reads the real records once |
| `test_f05_the_basis_is_the_measure_and_the_floor_not_a_fixed_text` | 7.38 | R1 | `scripts/ctai062/report.py:236-293 held_md(D)` | 7.4 s is the module fixture `data()` landing on this test |

### `tests/test_ctai029.py` (6 tests, 63.58 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_restore_puts_back_only_identifiers_and_disposition_on_entries_not_this_tasks` | 0.01 | R1 | `scripts/ctai029/restore_untouched.py:40-59 edits` |  |
| `test_no_text_names_the_host_the_entrys_own_route_was_refused_at_and_refuses_others` | 0.00 | R1 | `scripts/ctai029/no_text.py:32-50 decisions` |  |
| `test_candidates_keep_a_claim_another_points_entry_says_was_found_here` | 0.01 | R1 | `scripts/ctai015/candidates.py:95-106 keep_for` |  |
| `test_selection_skips_works_the_graph_holds_and_takes_each_new_work_once` | 36.90 | R2 | `scripts/ctai029/search.py:336-362 select` (reads the checkpoint :337 and the 4.75 MB manifest via `known_ids` :287-302) | the test parses the real manifest twice more (:131,148) |
| `test_search_sigkill_resume_matches_uninterrupted_and_asks_no_unit_twice` | 26.64 | W | `search.py` killed by SIGKILL and resumed in children (:43-69) |  |
| `test_concept_query_must_name_a_label_its_points_works_carry` | 0.02 | R2 | `scripts/ctai029/search.py:83-102 units` (reads `concepts_file` :86-88) |  |

### `tests/test_ctai057.py` (9 tests, 58.25 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_the_rule_and_the_search_settings_are_ctai015s_unchanged` | 0.00 | W-data | config equality |  |
| `test_points_reuse_ctai015_by_reference_and_never_copy` | 0.04 | W-data | points files |  |
| `test_every_cited_range_is_pinned_and_current` | 0.12 | W-data | `scripts/ctai057/run.py:111-125 check_pins` over the real tree |  |
| `test_every_candidate_has_exactly_one_verdict_with_a_reason` | 0.11 | W-data | `check_screen` over the real screen |  |
| `test_an_unread_candidate_is_refused` | 0.11 | R2 | `scripts/ctai057/run.py:238-262 check_screen` (reads screen.yaml :241) |  |
| `test_the_screen_is_the_reading_records_projection` | 0.08 | W-data | `build_screen` equals committed file |  |
| `test_a_hash_that_names_no_candidate_is_refused` | 0.09 | R2 | `scripts/ctai057/run.py:196-235 build_screen` (reads reading.yaml :198) |  |
| `test_chapter_1s_record_and_page_are_untouched` | 16.40 | W | two CTAI-015 `--check` children (:98-101) | duplicates test_ctai015 |
| `test_every_generated_file_is_current_and_the_pages_load_nothing` | 41.31 | W | `scripts/ctai057/run.py check` child (:104-109; main :449-460 rebuilds `c.Graph`) |  |

### `tests/test_review003f1_ctai009.py` (31 tests, 50.46 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_f02_a_transient_failure_is_asked_again_on_resume_until_max_unit_attempts` | 0.06 | R2 | `scripts/ctai009/common.py:292-332 Fetcher.get` (checkpoint file + fake calls) |  |
| `test_f02_an_answer_is_final_and_a_200_without_its_body_is_asked_again` | 0.06 | R2 | `Fetcher.get` :292-332 |  |
| `test_f02_an_off_allowlist_row_is_asked_again_once_the_allowlist_names_its_host` | 0.09 | R2 | `Fetcher.get` :292-332 |  |
| `test_f03_a_work_that_is_itself_a_notice_is_not_flagged_as_updated` | 0.01 | R1 | `scripts/ctai009/report.py:50-77 classify` |  |
| `test_f03_a_lifted_expression_of_concern_is_reported_lifted_not_standing` | 0.01 | R1 | `report.py:50-77 classify` |  |
| `test_f03_an_update_type_outside_the_named_three_renders_and_does_not_raise` | 0.01 | R1 | `scripts/ctai009/quality_page.py:71-85 notice_kind` |  |
| `test_f04_the_retraction_sentence_is_computed_from_the_flags_and_the_claims` | 14.66 | R1 | `scripts/ctai009/report.py:170-310 edges_md(st, T, man)` | 14.7 s is two `common.manifest()` reads (4.75 MB yaml) passed as an argument (:185,198) |
| `test_f04_the_defects_report_does_not_say_every_release_passes_when_one_failed` | 0.03 | R1 | `report.py:408-499 defects_md(state)` |  |
| `test_f04_the_quality_page_states_only_what_its_records_hold` | 14.29 | R2 | `scripts/ctai009/quality_page.py:86-266 build` (reads its record dir and `common.manifest()` :89) |  |
| `test_f04_the_authority_part_of_the_sources_check_reads_the_graph_config` | 0.01 | R2 | `scripts/ctai009/sources.py:96-109 authority_part` (reads the config path it is given) |  |
| `test_f05_the_ctai009_page_writer_does_not_write_the_shared_quality_page` | 0.02 | W-data | paths in config and run.sh |  |
| `test_f06_the_quality_page_builder_makes_no_request_names_the_retraction_and_has_no_em_dash` | 6.61 | R2 | `quality_page.py:86-266 build` |  |
| `test_f06_a_ceiling_stops_the_edges_run_with_exit_3_and_writes_nothing` | 6.33 | R2 | `scripts/ctai009/edges.py:288-340 main` (manifest read at edges.py:75 before the ceiling) |  |
| `test_f06_the_fetch_docstring_names_a_test_file_that_exists` | 0.00 | W-data | docstring vs tree |  |
| `test_f07_a_config_without_a_fetch_tunable_stops_by_name` | 0.02 | R1 | `scripts/ctai009/common.py:80-86 require` (reached through `Fetcher.__init__`) |  |
| `test_f07_flag_update_types_and_fred_osf_node_are_read_from_the_config` | 0.01 | R1 | `report.classify`, `scripts/ctai009/sources.py:120-248 checks` |  |
| `test_f07_every_consumer_config_carries_every_fetch_tunable` | 0.07 | W-data | five configs |  |
| `test_f08_the_undefined_count_counts_table_rows_and_not_prose` | 0.01 | R1 | `scripts/ctai009/dictionary.py:81-86 undefined_rows` | second half checks docs/data_dictionary.md (W-data) |
| `test_f09_a_reference_to_a_merged_survivor_is_an_edge_and_an_unread_work_is_not_isolated` | 0.01 | R1 | `scripts/ctai009/edges.py:117-177 step1_2` with a stub fetch port |  |
| `test_f10_the_fred_path_is_outside_the_archive_root_and_one_inside_is_refused` | 0.05 | R1 | `scripts/ctai009/edges.py:227-237 fred_path` | first half reads the real config (W-data) |
| `test_f11_a_fake_row_is_marked_and_a_real_run_does_not_answer_from_it` | 0.02 | R2 | `common.py:272-291 cached`, `get` |  |
| `test_f12_a_url_on_an_allowed_host_with_a_scheme_off_the_list_is_not_asked` | 0.01 | R2 | `Fetcher.get` :292-332 |  |
| `test_f12_a_body_over_max_body_bytes_is_not_kept` | 0.53 | W-adapter | `Fetcher.get` against a real local `http.server` (:415-426) |  |
| `test_f13_duplicate_keys_normalise_dois_and_skip_empty_titles` | 0.01 | R1 | `scripts/ctai009/defects.py:77-95 shared_keys` |  |
| `test_f13_a_missing_rerun_log_stops_the_defects_script` | 0.01 | R2 | `scripts/ctai009/defects.py:37-62 item2` |  |
| `test_f13_an_empty_weak_topic_set_and_a_failed_csv_read_render_sentences` | 7.48 | R1 | `report.py:78-94 share_sentence`, `edges_md` | 7.5 s is one `common.manifest()` read |
| `test_f13_the_release_check_compares_each_class_count` | 0.01 | R1 | `scripts/ctai009/common.py:123-133 release_row`, `:177-191 release_mismatch` |  |
| `test_f13_titles_are_escaped_in_markdown_tables` | 0.01 | R1 | `report.py:39-43 md` |  |
| `test_f13_a_licence_pattern_does_not_take_no_license_as_a_licence` | 0.01 | R1 | `scripts/ctai009/sources.py:78-81 licence_found` |  |
| `test_f13_a_row_asked_with_another_accept_is_not_reused` | 0.02 | R2 | `common.py:272-291 cached` |  |
| `test_f13_run_sh_runs_the_scripts_in_their_order` | 0.01 | W-data | run.sh text |  |

### `tests/test_ctai030.py` (3 tests, 50.07 s)

| test | gate s | class | where the rule lives | note |
|---|---:|---|---|---|
| `test_a_killed_pilot_pass_resumes_to_the_same_result_with_no_unit_asked_twice` | 50.03 | W | `scripts/ctai030/pilot30.py first` killed by SIGKILL and resumed (:49-83) | copy of test_ctai014's kill test; each child imports `links` (ledger replay) |
| `test_the_protocol_is_ctai014s_prompt_and_roles` | 0.03 | W-data | configs (:86-95) |  |
| `test_agreement_figures_are_the_published_formulas` | 0.01 | R1 | `scripts/ctai030/pilot30.py:68-107 agreement` |  |
