# SEL-169 Part A evidence: selecting the tests a code change needs, measured on seldon's suite

**Task:** `cc_tasks/2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite.md`
and its ADDENDUM 01 (research first, no build). The directory is named `sel163` because the task file names it so.
**Note:** `docs/design/2026-12-06_SEL-169_how_the_field_selects_tests_for_a_code_change_and_what_seldons_suite_measured.md`.

All measurement ran in shared clones of this branch at `5c86077` under `/tmp/sel169/` (`tools/make_clone.py`), never
in the worktree, with the primary's `.env` copied in and seldon's sibling repositories symlinked beside the clone. No
model calls were made by any tool: tokens 0.

## Pages

| file | what it is |
|---|---|
| `papers.md` | what the held copies say: the reading report, verbatim quotes with pages |
| `reaches.md` | step 2: the table, summarised (which functions and files each test file reaches) |
| `data/reaches.json.gz` | step 2: the table, whole |
| `replay.md` | step 3: the last 7 days of merged code changes, replayed against the table |
| `seeds.md` | step 4: the seeded code changes, judged by the whole suite, against the table and testmon |
| `testmon.md` | ADDENDUM 01 item 3: testmon's code read, its map built, its selections |
| `data/check_resume.txt` | CLAUDE.md s15.8: the recorder killed with SIGKILL mid-run and resumed |
| `data/replay_v2.json.gz`, `data/replay_diag_v2.json` | step 3: every merge's plan under readings A to C (row format 2 table), and the functions that widen each |
| `data/reach_select.json`, `data/reach_select_v2.json`, `data/tm_select.json` | step 4: each seed's selection by table row format 1, row format 2 and testmon |
| `data/seeds_judged.json`, `data/seeds_judged.json.reruns.jsonl` | step 4: each seed's failing files as judged, and the single-file reruns behind the judging |

## Tools (`tools/`; each has its method in its docstring)

| tool | step | does |
|---|---|---|
| `make_clone.py` | all | the scratch clone |
| `hook/sitecustomize.py` | 2 | the recorder loaded into every Python process of a unit: factory FAC-312's read recorder, plus coverage.py started in children |
| `reach_run.py`, `reach.toml` | 2 | one pytest process per test file under coverage; checkpointed per unit (s15) |
| `check_resume.py` | 2 | the s15.8 kill-and-resume test |
| `reads_rebuild.py` | 2 | rebuilds each unit's reads by kind from its raw log (stats are not reads) |
| `reach_table.py` | 2 | `reaches.md` and `data/reaches.json.gz` |
| `reach_index.py` | 3, 4 | the table as an index; the selection a change gets from it |
| `replay.py`, `replay_diag.py`, `replay_md.py` | 3 | the replay, why plans are wide, `replay.md` |
| `seed_candidates.py`, `seeds.yaml`, `seeds.py` | 4 | the seeds, chosen without the table; the seeded whole-suite runs; testmon's and the table's selections; the judging |

## How it was run (in order)

1. `python tools/make_clone.py . /tmp/sel169/rec` (and `/tmp/sel169/tmroot`, `/tmp/sel169/seedroot`).
2. `python tools/reach_run.py /tmp/sel169/rec/seldon /tmp/sel169/reach --primary /Users/brock/GitHub/seldon`
   (row format 1; 321 units, 5 workers, about 90 minutes beside testmon's build).
3. testmon's map: in `/tmp/sel169/tmroot/seldon`, `/tmp/sel169/tm/bin/python -m dotenv -f .env run --
   /tmp/sel169/tm/bin/python -m pytest tests/ -q -p no:cacheprovider --testmon -n 3`.
4. `python tools/seeds.py apply /tmp/sel169/seedroot/seldon`, then `seeds.py run ... narrow` and `... broad`, then
   `seeds.py select`, `seeds.py tmselect`, `seeds.py judge`.
5. `python tools/reads_rebuild.py`, `tools/replay.py`, `tools/replay_diag.py`, `tools/replay_md.py`,
   `tools/reach_table.py`.
6. After the seeds: row format 2 (copies of the package measured) re-recorded in `/tmp/sel169/reach_v2`, and steps
   3 to 5 repeated against it.
7. S14 and S15 each alone through the whole suite (`seeds.py run ... S14` and `... S15`): in the broad run S13's
   `pre-commit` failed before `commit-msg` and `prepare-commit-msg` ran. Then `seeds.py judge` with the narrow, broad,
   S14 and S15 junits, and `tools/seeds_md.py`.
