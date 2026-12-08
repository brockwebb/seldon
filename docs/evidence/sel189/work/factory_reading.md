# SEL-189: where factory's test time goes (a reading)

**Date:** 2026-12-08. **Repository read:** `/Users/brock/GitHub/factory` (no tests run, nothing changed there).
**Inputs:** `docs/evidence/sel189/data/factory_junit_profile.json`, from the whole-suite gate JUnit
`factory/logs/dispatch/2026-12-06_FAC-321_..._b2a54875.p422.junit.xml` (2,595 tests, 216 files, 437.3 test-seconds,
suite time 444.1 s, one worker). Also read: every whole-suite JUnit in `factory/logs/dispatch/` (192 runs,
2026-12-02 to 2026-12-06), the scoped JUnits of 2026-12-06, `factory/seldon.yaml` (the FAC-312 slices),
`factory/tests/conftest.py`, `factory/CLAUDE.md`, and the sources named below.
**Scripts** (copied from /tmp/sel189/ into this folder): `docs/evidence/sel189/tools/readers/f2.py` (per-test times), `f6.py`/`f7.py`
(per-test and suite-vs-sum over all JUnits), `census.py` (the regexes of Job 1), `f8.py` (slice seconds).

## 0. Wall against test-seconds: there is almost no gap

| reading | value |
|---|---|
| this run: gate record / JUnit suite time / sum of test times | 448.1 s / 444.1 s / 437.3 s |
| outside pytest (interpreter start, seldon's gate wrapper) | ~4 s |
| inside pytest but in no test (collection and import of 216 modules, `pytest_configure`'s mkdtemp, `pytest_sessionfinish`'s `rmtree` of the basetemp, `tests/conftest.py:60-91`) | ~7 s |
| 192 whole-suite runs: suite − sum of tests, median (max) | 12.5 s (48 s); median 2.2 % of the suite |
| 192 whole-suite runs: suite time median (min–max) | 590 s (256–1,232 s) |
| the same 114 `lane` tests on 2026-12-06 (9 scoped runs): sum of test times | 18.4 s to 84.6 s |

`conftest.py` holds no session fixture: one autouse function fixture (`_no_test_reaches_launchctl`, `:94-122`) that
monkeypatches `subprocess.run` per test (cheap) and the FAC-230 private basetemp. The suite runs with one worker
(`workers: 1`, no xdist in `pytest.ini`), so wall ≈ sum of test times. **The 450–640 s spread of full gates (and
256–1,232 s over the week) is the same tests stretched by host load, not overhead**: identical selections vary 4.6×.
The other cost is volume: 192 whole-suite runs in about 4.5 days (32 h of gate), while the suite grew from 1,521 to
2,595 tests; FAC-312's slices (`seldon.yaml:84-197`) now scope most check-ins to `lane` (19.5 test-seconds).

## Job 1: the costliest 20 files, what each builds before it asserts

Per-test times from the JUnit; "where the seconds are" says whether they are spread over tests, in one test, or in
sleeps.

| # | file | tests | s | builds before asserting | where the seconds are |
|---|---|---:|---:|---|---|
| 1 | `test_fac127.py` | 7 | 39.32 | a child **pytest session** over a probe + `test_fac39*` + `test_fac69*` (5 files, 77 tests) (`:89-100`); real-tree text scans (`:44-58`, `:103-120`) | one test: `test_item2_a_module_sorting...` 38.41 s. Same 77 tests cost 9.7 s in-suite; the rest is a fresh session's start, collection and load |
| 2 | `test_fac88_open_copies.py` | 50 | 13.36 | for the §15.8 test: a local `ThreadingHTTPServer` with **0.4 s per request delay** (`:120-152`), three CLI child processes, SIGKILL (`:179-212`); the rest call pure functions or `cmd_*` in-process on tmp files | one test 12.53 s, of which ~9.6 s is the injected 0.4 s delay (6 units × 2 lookups × 2 runs); 48 tests ≤ 0.04 s |
| 3 | `test_fac89_extract.py` | 14 | 12.71 | a fake `squiddy` kit script (`:25-46`) run as a child per unit by the driver CLI child (`:88-91`), `FAC89_SLEEP=0.4` per unit in the kill test (`:223`); one test parses the live 7 MB `graphs/factory-kg/corpus/manifest.yaml` (`:118-129`) | kill test 7.40 s; four CLI-driven tests 0.9–1.4 s each; live-manifest parse 1.37 s |
| 4 | `test_fac151.py` | 23 | 12.17 | a fake kit that sleeps 0.1 s per step and holds **1.5 s inside each write** (`:48-79`, `:110`); FAC-122's scratch git tree reused (`:37-40`); a scratch `git init` (`:361-383`); a flock thread with `sleep(0.3)` (`:310-317`) | `test_fac194_...` 7.55 s (holds); four tests 0.3–1.95 s; 18 tests ≤ 0.02 s |
| 5 | `test_fac122_disk_where.py` | 11 | 11.76 | a **scratch git repository with four linked worktrees**, rebuilt per test (`tree` fixture `:27-60`: init, commit, 4 × `worktree add`, a commit, leases, an event store) | spread: every test 0.89–1.20 s, i.e. the fixture |
| 6 | `test_fac191.py` | 13 | 10.97 | a driver in a child Python (`:143-145`) running a fake kit (60 steps × 0.1 s sleep, `:45-70`), SIGKILL of the driver or its group, `ps` polling | two kill tests 4.53 + 4.42 s, child-group stop 1.89 s; 10 tests ≤ 0.02 s |
| 7 | `test_fac81.py` | 29 | 10.45 | a fake `seldon` on `PATH` (`:42-88`) driven by the search CLI as a child per run (`:97-103`); the `repo` toy fixture of `test_after_action_facts.py:52` (files + events, git log fails fast) | kill test 3.58 s; six CLI-run tests 0.56–1.16 s; `aaf.collect` tests 0.13–0.20 s |
| 8 | `test_library_mcp.py` | 9 | 9.50 | a **child MCP server** over stdio per test (`:108-127`) plus CLI child runs (`:103-105`) | spread: seven tests 1.14–2.10 s, each one server start |
| 9 | `test_fac01_fetch.py` | 4 | 9.19 | local HTTP server with 0.4 s delay (`:23-43`, `:67`), CLI child, SIGKILL | kill test 6.94 s; three ≤ 0.92 s |
| 10 | `test_fac189_queue_not_moving.py` | 17 | 9.11 | the coordinator **`World`** (`test_coordinator_tick.py:83-153`: tmp factory + repo, copied YAML, two event stores) and in-process `ct.tick`; one test replays the real excerpt with 64 ticks (`:276-300`) | replay 5.38 s; 15 tests 0.2–0.4 s each |
| 11 | `test_fac203_verify_diag_from_another_repository.py` | 5 | 7.84 | two scratch git checkouts each with a linked worktree (`:45-64`), the tick CLI as a child (`:67-71`) | spread, 1.2–2.5 s per test |
| 12 | `test_fac46_pages_and_jobs.py` | 26 | 7.80 | `planted` site trees; jobs' `main` in-process; a §15.8 driver child (`:359-397`); `git check-ignore` on the real tree (`:301`) | spread, 0.3–1.24 s |
| 13 | `test_fac180_voice_measure.py` | 14 | 6.57 | CLI child with fake model client (`:175-178`), SIGKILL of its group (`:211`) | kill 3.62 s, rerun 1.43 s; 10 tests 0.00 s |
| 14 | `test_fac67.py` | 22 | 6.25 | a FIFO writer thread that **sleeps 3 s and is joined** (`:259-281`); `governed_repo` with seldon's `dispatch`/`filing` locks (`:48-75`); `World` | 3.03 s is the joined sleep; lock tests ~1 s |
| 15 | `test_inbox_route.py` | 36 | 6.00 | three tmp graphs + generated PDFs (`:29-70`), in-process `Router.run`; `xattr` children (`:286`, `:328`) | spread, 0.15–0.75 s |
| 16 | `test_fac14_register.py` | 4 | 5.86 | seldon's `decisions` module over the real `decisions.md` and `docs/decisions/` (`:14-50`); a `git init` copy (`:53-63`) | spread, 0.7–2.3 s (real-tree register read) |
| 17 | `test_fac177.py` | 38 | 5.58 | scratch git repos (`:44-60`), a SIGKILLed remove run (2.55 s) | one test 2.55 s; rest ≤ 0.8 s |
| 18 | `test_plan_page.py` | 17 | 5.57 | the plan-page script as a **child per test** (`:154-160`); one test copies the real event store and `cc_tasks/` (`:392-427`) | real-store test 3.39 s; 16 tests ~0.11 s each (interpreter start + YAML) |
| 19 | `test_fac222_quiet_window_drain.py` | 17 | 5.51 | a **scratch git repository per test** (`env` from `test_fac198_quiet_window.py:42-54,121-126`) and a **fake `seldon` child** per test (`:76-81`) | spread, 0.15–0.41 s per test |
| 20 | `test_fac133_full_runs.py` | 7 | 5.44 | a scratch git repository (`:48-110`) | spread, 0.65–1.52 s |

### Counts across all 216 files (regex over each file's source; seconds from the JUnit)

"Direct" counts a file whose own text matches. A file that imports a fixture from another test module (for example
`test_fac222` from `test_fac198`, `test_fac151` from `test_fac122`) is missed by "direct" and over-counted by
"inherited" (every import is followed, used or not), so the truth lies between; both are given.

| kind | files direct | tests | s | share | files inherited | s inherited |
|---|---:|---:|---:|---:|---:|---:|
| scratch git repository (`git init`) | 27 | 373 | 95.2 | 22 % | 58 | 190.2 |
| any git subprocess | 42 | 639 | 147.4 | 34 % | 80 | 234.9 |
| seldon library import (`from seldon...`) | 26 | 391 | 54.9 | 13 % | 78 | 184.3 |
| seldon CLI / dispatcher as a process, `make_project` | **0** | 0 | 0 | 0 % | 0 | 0 |
| Neo4j | **0** | 0 | 0 | 0 % | 0 | 0 |
| child Python process (tool CLI, fake kit, fake seldon) | 49 | 754 | 243.3 | 56 % | 76 | 285.8 |
| SIGKILL / resume (§15.8) | 17 | 290 | 101.3 | 23 % | 28 | 131.9 |
| literal sleep ≥ 0.1 s | 24 | 404 | 131.0 | 30 % | 57 | 233.4 |
| local HTTP server | 2 | 54 | 22.5 | 5 % | 7 | 51.9 |
| nested pytest session | 3 | 13 | 45.7 | 10 % | 3 | 45.7 |
| coordinator `World` / `ct.tick` | 41 | 605 | 84.2 | 19 % | 66 | 157.8 |
| MCP stdio child | 1 | 9 | 9.5 | 2 % | 1 | 9.5 |
| real-tree scan (`rglob`, live manifest, real event store, `ls-files`) | 30 | 509 | 156.1 | 36 % | 85 | 276.6 |
| none of these | 97 | 961 | 56.7 | 13 % | 59 | 16.4 |

File-level counts overstate a kind's seconds: in most files one test uses the heavy fixture and the rest are pure.
The test-level split of the 71 tests ≥ 1 s (192.4 s, 44 % of the suite) is the sharper reading:

| mechanism (test-level, read by hand) | tests | s |
|---|---:|---:|
| §15.8 SIGKILL/resume across a child (fac88, fac89, fac01, fac191 ×2, fac180, fac81, fac292, fac177, fac211, fac102, fac138) | 12 | 52.8 |
| nested pytest session (fac127 item 2 38.4 s; fac228 3.7 s) | 2 | 42.1 |
| live data of the real tree (7 MB manifest parsed fresh in 8 tests ≈ 11.0 s; real event store, `decisions.md`, inventory) | 15 | 25.0 |
| the tool's CLI or MCP server as a child per test (library_mcp ×7, fac203 ×4, fac89, fac180, fac81 ×2, fac46) | 15 | 23.1 |
| stop/ceiling timing with deliberate holds (fac194 1.5 s holds, fac229, fac191 group stop, review007/009, fac120, fac80, spec_check `sleep 30` vs 1 s timeout) | 10 | 22.8 |
| scratch git repository per test (fac122 ×9, fac133 ×2, fac151 f06) | 12 | 14.5 |
| coordinator `World` ticks (fac189 replay 5.4 s, fac69, fac63, fac119) | 4 | 9.2 |
| a fixed sleep joined by the test (fac67 n15) | 1 | 3.0 |
| **total** | **71** | **192.4** |

### Regexes (Python, `re.M`; for counting over `git show <rev>:tests/<file>`)

| kind | regex |
|---|---|
| scratch git repository | `(?s)["']git["'][^\n]{0,80}?["']init["']\|\b_?g(?:it)?\(\s*(?:[^()\n]*,\s*)?["']init["']` |
| any git subprocess | `\[\s*["']git["']\s*,` |
| seldon library import | `^\s*(?:from\|import)\s+seldon\b\|importorskip\(\s*["']seldon` |
| seldon CLI / dispatcher process | `(?:subprocess\.(?:run\|Popen\|check_output\|check_call)\|\bPopen)\(\s*\[\s*["']seldon["']\|\bmake_project\b\|["']dispatch["']\s*,\s*["']once["']` |
| Neo4j | `^\s*(?:from\|import)\s+neo4j\b\|GraphDatabase\|bolt://` |
| child Python process | `\[\s*(?:sys\.executable\|PY)\s*,\|command=sys\.executable\|f["']#!\{sys\.executable\}\|FAKE[A-Z_]*\.format\(py=sys\.executable` |
| SIGKILL / resume | `SIGKILL` |
| literal sleep ≥ 0.1 s | `time\.sleep\(\s*(?:[1-9]\|0?\.\d*[1-9])` |
| local HTTP server | `HTTPServer\|socketserver` |
| nested pytest | `(?:sys\.executable\|PY)\s*,\s*["']-m["']\s*,\s*["']pytest["']` |
| coordinator World / tick | `\bWorld\(\|import[^\n]*\bWorld\b\|\bdiag_world\(\|\bct\.tick\(` |
| MCP stdio child | `StdioServerParameters\|stdio_client` |
| real-tree scan | `\.rglob\(\|event_log_of\(\|corpus["']?\s*/\s*["']manifest\.yaml\|corpus/manifest\.yaml\|ls-files` |

(`\|` is a table escape: the regex has a bare `|`.) The "inherited" reading follows
`^\s*(?:from\s+(\w+)\s+import|import\s+(\w+))` to other modules under `tests/`. `census.py` holds both.

## Job 2: the costliest 10 files, each test classed

Classes as in `docs/evidence/sel183/classification_launch.md`: **R1** the rule is already a function free of
effects (named); **R2** the rule sits inside a command or an effectful function (lines named); **W** wiring, a
whole-process claim; **W-adapter** one adapter's real behaviour. A test with several claims is classed by its name.

### Per-file counts and seconds

| file | R1 | R2 | W-adapter | W | R1 s | R2 s | W-ad s | W s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_fac127.py` | 5 | 0 | 0 | 2 | 0.91 | 0 | 0 | 38.41 |
| `test_fac88_open_copies.py` | 19 | 30 | 0 | 1 | 0.01 | 0.82 | 0 | 12.53 |
| `test_fac89_extract.py` | 4 | 8 | 1 | 1 | 1.37 | 3.91 | 0.01 | 7.40 |
| `test_fac151.py` | 7 | 10 | 4 | 2 | 0.04 | 1.51 | 1.13 | 9.50 |
| `test_fac122_disk_where.py` | 4 | 3 | 2 | 2 | 4.17 | 3.01 | 2.32 | 2.26 |
| `test_fac191.py` | 1 | 9 | 0 | 3 | 0.01 | 0.13 | 0 | 10.84 |
| `test_fac81.py` | 10 | 15 | 1 | 3 | 2.05 | 3.44 | 0.88 | 4.09 |
| `test_library_mcp.py` | 3 | 2 | 0 | 4 | 1.26 | 2.36 | 0 | 5.89 |
| `test_fac01_fetch.py` | 1 | 1 | 1 | 1 | 0.53 | 0.92 | 0.79 | 6.94 |
| `test_fac189_queue_not_moving.py` | 11 | 4 | 0 | 2 | 2.70 | 0.79 | 0 | 5.61 |
| **total (177 tests, 138.5 s)** | **65** | **82** | **9** | **21** | **13.1 (9 %)** | **16.9 (12 %)** | **5.1 (4 %)** | **103.5 (75 %)** |

The inverse of seldon's SEL-183 reading: here the rules are already functions and their tests are cheap; three
quarters of the seconds are in 21 wiring tests, and most of those are tests the constitution requires (§15.8).

### Per test (tests under 0.05 s grouped)

**`test_fac127.py`** (`scripts/coordinator_tick.py`, `tests/`)

| test | s | class | where the rule lives / note |
|---|---:|---|---|
| `test_item2_a_module_sorting_before_fac39_that_imports_fac63_breaks_nothing` | 38.41 | W | one module object per script across a session; reruns 77 tests in a child session. Median 58.2 s (27–156 s) over 192 whole-suite runs, 9.9 % of each, 12,036 s in total; in the `documents` slice too |
| `test_item2_no_test_writes_a_script_into_sys_modules` | 0.50 | R1 | AST scan in the test (`:103-120`); holds the cause item 2 reproduces |
| `test_item1_no_text_says_the_coordinators_grant_is_the_spend_cap` | 0.36 | R1 | `withdrawn_wording(read)` `:44-54` over the real tree |
| `test_item1_each_named_text...`, `test_item1_the_day_limit_item...`, `test_item3_the_review_template...` | 0.05 | R1 | real-file text; `ct.day_limit_item` |
| `test_item2_test_hive_binds_the_module_every_other_test_binds` | 0.00 | W | module identity in this session |

**`test_fac88_open_copies.py`** (`scripts/fac88_open_copies.py`)

| test | s | class | where |
|---|---:|---|---|
| `test_sigkill_mid_loop_then_resume_equals_an_uninterrupted_run` | 12.53 | W | §15.8; `run_units` `:501-542` across three children; ~9.6 s is the server's 0.4 s delay |
| `test_confirm_runs_the_checkpointed_loop_and_resumes_by_skip` | 0.52 | R2 | `cmd_confirm` `:1140-1148` → `run_units` `:501-542` (skip by key in the loop) |
| 19 pure-function tests (`extract_ids` ×2, `lookup_url`, `classify` ×2, `publisher_locations`, `openalex_locations`, `best_search_hit`, `first_page_match` ×2, `set_fields`, `yaml_scalar`, `judge_candidate` ×2, `on_allowlist` ×2, `unit_id`/`fetch_choice` ×2, `candidate_url`, the work-row test) | 0.01 | R1 | those functions (`:181-326`, `:553-622`, `:719-751`, `:1060-1110`) |
| 29 command tests: `cmd_enter` ×6 (`:1185-1239`), `cmd_direct`/`direct_rows` ×6 (`:1436-1482`), `cmd_hold` ×5 (`:818-877`, `write_held_md` `:914-1055`), `cmd_declare` ×5 (`:1319-1352`), `cmd_agentscan` (`:1388-1417`), `read_checkpoint` torn/bad ×2, `load_config` profile (`:147-166`), `page_one`/`ocr_page_one` ×3 (`:625-675`) | 0.30 | R2 | rules inside commands that read and write tmp files; each ≤ 0.05 s |

**`test_fac89_extract.py`** (`scripts/fac89_extract.py`)

| test | s | class | where |
|---|---:|---|---|
| `test_sigkill_mid_loop_then_resume_equals_an_uninterrupted_run_and_calls_no_unit_twice` | 7.40 | W | §15.8; `FAC89_SLEEP=0.4` per unit |
| `test_the_token_ceiling_stops_new_documents_and_exits_3` [0.0, 1.0] | 1.64 | R2 | ceiling read between documents in `_run` `:600-768`; the 1.0 case holds the kit 1 s on purpose (FAC-224) |
| `test_the_live_graph_limits_the_kit_to_works_by_configuration` | 1.37 | R1 | a data check; the seconds are `yaml.load` of the live 7 MB manifest |
| `test_a_rerun_skips_what_is_done_and_part_b_waits_for_a_passed_gate` | 1.31 | R2 | skip by key in `_run` `:600-768`; `gate_passed` `:558-562`; four CLI children |
| `test_a_provider_refusal_stops_at_the_document_in_hand_with_no_retry` | 0.86 | R2 | `_run`; `refused` `:502-509` is pure |
| `test_review006_f05_...`, `test_only_limits_the_plan...`, `test_review006_f06_pilot_set_never_overwrites...`, `test_a_grounding_check...` | 0.10 | R2 | `plan_ids` `:512-547`, `cmd_pilot_set` `:200-234`, `spot_check` `:985-1020` |
| `test_only_held_admitted...`, `test_the_pilot_is_five_quantiles...`, `test_review006_f06_fac112s_config...` | 0.00 | R1 | `classify` `:146-162`, `quantile_picks` `:189-197`, config |
| `test_a_torn_last_line_is_redone...` | 0.01 | W-adapter | journal `read_rows`/`append_row` |

**`test_fac151.py`** (review fixes across several scripts)

| test | s | class | where |
|---|---:|---|---|
| `test_fac194_a_stop_inside_the_steps_write_leaves_a_count_the_test_can_read` | 7.55 | W | a SIGTERM landing inside a write; the fake kit holds 1.5 s per write (`:110`) |
| `test_review007_f06_each_removal_is_journalled_as_it_returns_and_a_kill_keeps_what_was_done` | 1.95 | W | `disk_where.remove` `:1085-1116` interrupted, on FAC-122's git tree |
| `test_review007_f02_the_token_ceiling_sees_the_live_kits_spend_inside_a_document` | 1.12 | R2 | `fac89_extract._run`/`supervise` `:847-883`; `in_document_tokens` `:309-325` |
| `test_review007_f16_the_scan_key_holds_the_interpreter...` | 0.80 | W-adapter | `fac133_full_runs._scan_key` over a scratch git repo |
| `test_review007_f09_append_waits_for_another_writers_lock` | 0.32 | W-adapter | flock; `sleep(0.3)` |
| `test_review007_f22_only_requirements_of_the_needs_document_count_as_needs` | 0.32 | R2 | `fac40_unclaimed.factory_records` |
| 8 more R2 (f02 segments, f03 lsof `disk_where.process_cwds` `:437-463`, f21 `floor_text` `:987-1004`, f08 `cmd_enter`, f15 `cmd_hold`, f11 `fac83_test_reach.collect`, f18 `kit_rows.stow`, f19 `cmd_pilot_set`) | 0.07 | R2 | each ≤ 0.01 s |
| 7 R1 (f05 `disk_where.removal_blockers` `:601-636` on a `Worktree` value; f07 `search_with_retry`; f10 `model_check`; f15/f17/f21/f23 config and text) | 0.04 | R1 | |
| f04 `read_events`, f20 `checkpoint.write_whole` | 0.01 | W-adapter | |

**`test_fac122_disk_where.py`** (`scripts/disk_where.py`; every test pays the ~0.9 s `tree` fixture)

| test | s | class | where |
|---|---:|---|---|
| `test_blockers_name_the_failed_test` | 0.89 | R1 | `removal_blockers` `:601-636` (pure over `Worktree` `:470-492`) |
| `test_rebased_and_merged_branch_is_patch_equivalent_but_still_not_removed` | 1.13 | R1 | same |
| `test_patch_equivalent_test_refuses_unmerged_work_and_an_in_progress_task` | 1.06 | R1 | same |
| `test_tracked_modification_blocks_removal` | 1.09 | R1 | same (`tracked_changes` is the git fact) |
| `test_measure_reads_sizes_record_and_classes` | 1.20 | W-adapter | `read_repo` `:540-598` (git worktree list, cherry, status, sizes) |
| `test_patch_equivalent_test_passes_a_rebased_and_merged_branch` | 1.12 | W-adapter | `unmerged_patches` `:285-295` (`git cherry`) |
| `test_remove_takes_only_the_clean_merged_one_and_keeps_its_branch` | 1.07 | R2 | `remove` `:1085-1116` |
| `test_dry_run_removes_nothing` | 0.90 | R2 | `remove` |
| `test_remove_with_patch_equivalent_test_takes_the_rebased_one_and_keeps_branches` | 1.04 | R2 | `remove` |
| `test_cli_measure_writes_markdown`, `test_cli_remove_accepts_the_merge_test` | 2.26 | W | `main` `:1154-1176` |

**`test_fac191.py`** (`scripts/fac89_extract.py` driver and kit)

| test | s | class | where |
|---|---:|---|---|
| `test_f25_a_driver_sigkilled_mid_document_has_its_settled_usage_counted_exactly_once` [alone, with_its_group] | 8.95 | W | §15.8; the kit sleeps 0.1 s × 60 steps |
| `test_f25_stopping_the_kit_stops_its_children_too` | 1.89 | W | `stop_group` `:414-437` on a real process group |
| 9 R2 (intent journalled `_run`; `reconcile` `:450-477`; `RM.build` ×6; `RB.main`) | 0.13 | R2 | |
| `test_f25_a_mark_is_kept_relative_to_the_checkout...` | 0.01 | R1 | `document_mark` `:299-306` |

**`test_fac81.py`** (`scripts/fac75_library_search.py`, `fac40_extract.py`, `after_action_facts.py`, `fac40_unclaimed.py`)

| test | s | class | where |
|---|---:|---|---|
| `test_f26_a_killed_search_resumes_to_the_same_journal...` | 3.58 | W | §15.8 |
| `test_f25_top_and_the_catalog_and_manifest_bytes_are_in_the_key`, `test_f25_a_new_index_release_is_searched_again_not_skipped` | 2.04 | R1 | `unit_key` `fac75_library_search.py:84-86`, `done_keys` `:121-123`; driven through 2–3 CLI children each |
| `test_f26_a_failed_unit_is_a_row_retried...`, `..._reply_that_is_not_json...`, `..._wall_clock_ceiling...`, `..._progress_is_written...` | 2.42 | R2 | `run` `:268-318`, `seldon_search` `:133-156`, `Progress` `:199-223` |
| `test_f26_a_torn_last_line_is_redone...` | 0.88 | W-adapter | `read_journal` `:93-118` |
| f28 ×2, f29, f30, f31, f34 | 1.0 | R2 | `after_action_facts.collect` `:374-718` (345 lines, reads events and git log) |
| f27 ×3, f33, f38 | 0.04 | R2 | `fac40_extract.cmd_check`/`cmd_gate`, `tab.main`, `build` |
| f35 refresh, f36 retired runners via `sh` | 0.51 | W | |
| f32 ×6 (`fac40_unclaimed.by_place`), f36 no tool under logs, f37 docstring | 0.01 | R1 | |

**`test_library_mcp.py`** (`scripts/library_mcp.py`, `scripts/library.py`; each server test pays ~1.1 s of server start)

| test | s | class | where |
|---|---:|---|---|
| `test_each_tool_answers_the_same_as_the_cli`, `test_each_tool_is_listed_and_inventory_is_not`, `test_no_private_path_or_file_name_in_any_tool_output`, `test_inventory_cannot_be_reached_through_the_server` | 5.89 | W | `create_server` `:113-160` |
| `test_a_server_block_missing_from_the_config_is_refused_at_start` | 1.25 | R1 | `server_config` `:62-77`, reached through a child |
| `test_want_for_a_work_held_only_on_a_shelf_names_the_shelf` | 1.14 | R2 | `library.want` `:584-635` (appends a request row) |
| `test_a_stale_catalog_is_refused_with_the_clis_message` | 1.22 | R2 | `library.load_catalog` `:201-210` |
| `test_the_server_is_named_library...`, `test_the_code_names_no_path_or_host` | 0.01 | R1 | config, source text |

**`test_fac01_fetch.py`** (`scripts/fac01_fetch.py`)

| test | s | class | where |
|---|---:|---|---|
| `test_sigkill_then_resume_equals_uninterrupted_and_refetches_nothing_finished` | 6.94 | W | §15.8; server delay 0.4 s |
| `test_a_receipted_unit_whose_file_is_gone_is_fetched_again_and_compared` | 0.92 | R2 | `held_intact` `:94-101` in `main` `:208-281` |
| `test_curl_client_holds_the_same_bytes...` | 0.79 | W-adapter | `CurlSession` `:123-149` |
| `test_host_off_the_allowlist_is_refused_before_any_request` | 0.53 | R1 | `host_allowed` `:104-106`, through a CLI child and a server |

**`test_fac189_queue_not_moving.py`** (`scripts/age_watch.py`, `scripts/silent_intervals.py`, via `World.tick`)

| test | s | class | where |
|---|---:|---|---|
| `test_on_the_real_excerpt_the_premise_fact_comes_at_the_first_tick...` | 5.38 | W | 64 ticks over `tests/fixtures/fac189_factory_events_2026-12-02.jsonl`, rewriting the store each tick |
| `test_a_premise_waiting_on_a_later_date_is_one_judgment_fact_at_the_first_tick` | 0.28 | R1 | `age_watch.premise_waits` `:1502-1525` (pure over the board) |
| `test_no_premise_fact_when_the_date_is_past...` ×4 | 0.84 | R1 | same |
| `test_build_work_waiting_with_a_slot_free...`, `test_a_check_ins_launch_and_finish...`, `test_a_build_finish_after_a_launch...`, `test_no_queue_fact...` [full_house, empty_queue] | 1.55 | R1 | `silent_intervals.queue_now` `:2033-2055`, `last_build_move` `age_watch.py:1632-1638`; the view is built by `queue_view` `:1581-1629`, which reads task text |
| `test_the_count_replays_the_stall_as_one_queue_episode_from_the_excerpt` | 0.03 | R1 | `silent_intervals.queue_history` |
| `test_no_queue_fact...` [owner_stop] | 0.34 | R2 | `queue_reading` `age_watch.py:1649-1655` reads `seldon.yaml` and the stop file |
| `test_a_task_that_cannot_launch_is_not_counted_as_work_waiting` | 0.21 | R2 | `cannot_launch` `:1779-1797` (streaks from file) |
| `test_the_pass_logs_holder_is_attached_to_the_facts_words` | 0.23 | R2 | `pass_explanation` `:1664-1699` reads the pass log |
| `test_a_raised_queue_routes_a_diagnosis_to_the_fallback_repository` | 0.01 | R2 | `diagnose_step` |
| `test_the_check_in_carries_one_line_on_whether_each_queue_moved` | 0.23 | W | the check-in's text (`queue_line` `:1747`) |

## Job 3: does factory have the anti-pattern?

**Not in seldon's form, and only mildly in its own.** No factory test drives the seldon dispatcher, runs a
`seldon` CLI process, calls `make_project`, or touches Neo4j (all four regexes: 0 files); `from seldon...` imports
are of parsers and small helpers. Factory's nearest "general fixture" is the in-process coordinator `World`
(`test_coordinator_tick.py:83-153`, 41 files, 19 % of seconds at file level), but its tests cost 0.2–0.4 s each and
the rules they check already live in pure functions over a board (`premise_waits`, `queue_now`). In the costliest
10 files the rules are extracted (R1 + R2: 147 of 177 tests, 30 s, 22 %); the seconds are in 21 wiring tests
(103.5 s, 75 %), and 12 of the suite's slowest tests (52.8 s) are §15.8 kill-and-resume tests the constitution
requires. So factory is far along: it has ports and rules; what it pays for is a few deliberate whole-process tests
whose waits are wall-clock sleeps.

**Its first seam is one test.** `test_fac127.py::test_item2_a_module_sorting_before_fac39_that_imports_fac63_breaks_nothing`
(`:89-100`) runs a child pytest session over 5 files (77 tests) to reproduce FAC-119's failure, which was one test,
`test_fac69_pages_hive.py:187` `test_f31_a_relay_whose_ledger_row_was_lost_is_not_posted_twice` (FAC-127 RESULT
`:82-83`). It took 38.4 s here, median 58.2 s (27–156 s) across 192 whole-suite runs: 9.9 % of every full gate and
12,036 s (3.3 h) in 4.5 days, and it is in the `documents` slice (190.7 of whose test-seconds it is a fifth). The
cause it guards is already held statically by `test_item2_no_test_writes_a_script_into_sys_modules` (0.50 s,
`:103-120`). Narrowing the child session's targets to the probe, `test_fac39*` and that one node would keep the
reproduction at a fraction of the cost.

**Next seams, with the seconds behind each** (this run):

| seam | seconds | what |
|---|---:|---|
| §15.8 kill tests wait on wall-clock delays (0.4 s per HTTP request in fac88/fac01, `FAC89_SLEEP=0.4`, 0.1 s × 60 kit steps in fac191, 1.5 s holds in fac194) | 60.4 in these tests (12 kill tests + fac194); the share that is waiting is estimated from the delays, not measured | the kill lands mid-loop by timing; a deterministic barrier (the child blocks after N units until the test kills it) would keep the claim and drop most of the wait |
| the live 7 MB `graphs/factory-kg/corpus/manifest.yaml` parsed afresh in 8 tests (fac89, fac140 ×3, fac157, fac112 ×3) | ~11.0 | one parse per session |
| `test_fac122` rebuilds a four-worktree git tree per test while `removal_blockers` (`disk_where.py:601-636`) is pure and `test_fac151.py:183` already tests it on a `Worktree` value | ~4.2 (R1 tests) of 11.8 | the R1 tests on values, the fixture for the adapter tests |
| `test_fac222` builds a scratch git repository and starts a fake `seldon` child per parameter to check `status_shape_errors` (`quiet_window.py:370-384`, pure) | ~4.7 (14 tests) | call the pure function |
| `test_fac67.py:259-281` joins a writer thread that sleeps 3 s after the reader has already returned | 3.0 | |

**The real cost is not overhead.** Wall exceeds test-seconds by ~2 % (median 12.5 s of 590 s over 192 runs:
collection and import of 216 modules, the basetemp's mkdtemp and rmtree, ~4 s of gate wrapper). Wall varies 4.6×
for identical selections with host load, and the full suite ran 192 times in 4.5 days while it grew by 1,074
tests. FAC-312's slices cut the run count; the load spread and fac127's child session are the two levers left that
are larger than any one rule-extraction.
