# SEL-189: critical-thinking-ai (the book), where its test time goes and who should own each test and script

**Date:** 2026-12-08. **Read-only:** no test or script was run in the book; its sources, gate records and git history
were read. **Method:** SEL-183's (`docs/evidence/sel183/`), on the book's own records. The detailed readings are in
`work/ctai_tests_reading.md` (the costliest 20 and 10 files) and the ownership table `book_ownership.csv` (every file
under `tests/` and `scripts/`, joined from `work/ctai_tests_ownership.csv` and `work/ctai_scripts_ownership.csv` by
`tools/ownership_totals.py`). Reader sessions classed most rows; the readings name which.

## 1. The suite and the gate (step 1)

| measure | value | source |
|---|---:|---|
| newest whole-suite JUnit | CTAI-089's gate, 2026-12-06 17:03Z, one worker | `data/critical-thinking-ai_gate_records.json` |
| tests / files | 1,010 / 91 | `data/critical-thinking-ai_junit_profile.json` |
| test-seconds | 1,519.0 | same |
| costliest 10 % of tests (101) hold | **94.4 %** (1,434 s) | same |
| costliest 10 % of files (9) hold | 54.9 % | same |
| median test | 0.026 s | same |
| gate wall, last 20 gates (all full, all one worker) | median **1,461 s**, 958–1,565 s | `gate_run` events in the book's store |
| the same gate when it was declared (CTAI-024, 2026-11-28) | 54 tests, 215 s | the book's `seldon.yaml` comment on `gate_command` |

In eight days the suite went from 54 tests and 215 s to 1,010 tests and about 1,460 s, and every merge runs all of it
(CTAI-089 declared no slices because 59 of 91 files read `docs/`).

## 2. Heavy fixtures (step 2)

No database, no network, no kit pass, and one scratch git repository in the whole suite (3 s). The seconds are
reads of the real tree, mostly inside child processes:

| what the costliest 20 files build before they assert | tests | seconds | share of the top 20's 1,220.7 s |
|---|---:|---:|---:|
| a child process re-running a generator's `--check` / `check` / `plan` over the real tree (each replays the 55 MB ledger) | 24 | 571.6 | 46.8 % |
| a §15.8 SIGKILL-and-resume harness (two or three children, fake sleeps) | 12 | 332.8 | 27.3 % |
| parsing the real 4.75 MB `corpus/manifest.yaml` | 20 | 190.6 | 15.6 % |
| the ledger replayed in the test process | 2 | 60.8 | 5.0 % |
| the real graph tree hashed | 1 | 28.9 | 2.4 % |
| other | | 36.0 | 3.0 % |

Across all 91 files (`data/critical-thinking-ai_growth.json`, markers in `tools/heavy_markers.json`; a file counts
once per kind): child process 50 files / 1,220 s; SIGKILL harness 27 / 658 s; real manifest 26 / 374 s; in-process
ledger replay 5 / 261 s; the primary checkout's served export 9 / 151 s. **69 of 91 files use at least one and hold
1,479 of 1,519 test-seconds (97 %).** The same four generators (CTAI-015, -057, -065, -066) are re-checked from four
test files, so one gate replays the ledger about 13 times for them alone.

## 3. Growth (step 3)

| ISO week | new test files | using a heavy fixture | share | s per test, heavy files | s per test, the rest |
|---|---:|---:|---:|---:|---:|
| 2026-W48 | 24 | 17 | 71 % | 3.04 | 0.08 |
| 2026-W49 | 67 | 52 | 78 % | 1.50 | 0.29 |

By month: November 38 files (74 % heavy), December 53 (77 %). Classed by each file's source today, as SEL-183 did.
The book started heavy and stayed heavy: there was no light period for the share to grow from.

## 4. The costliest 10 files, classed (step 4)

| class | tests | seconds | share |
|---|---:|---:|---:|
| R1, rule already a pure function | 34 | 30.3 | 3.4 % |
| R2, rule inside an effectful function | 29 | 128.0 | 14.5 % |
| W, wiring (all 25 are child processes: 18 generator checks, 7 kill-and-resume) | 25 | 722.7 | 81.7 % |
| W-data, a fact about the tracked tree, no rule | 36 | 3.1 | 0.4 % |
| W-adapter | 1 | 0.5 | 0.1 % |

Two R2 places hold 98 s: `test_review009f2.py` F-04 (60.8 s; `refused_claims` membership inside
`scripts/ctai015/evidence.py:203-321`) and `test_ctai029.py`'s selection test (36.9 s; `select` over the real
manifest parsed three times).

## 5. Verdict (step 5)

**It has the anti-pattern, in its own form, and it is the whole suite.** Seldon's form was one rule checked by driving
the whole dispatcher. The book's is one fact checked by re-running a generator, or a whole checkpointed loop, over
the real tree in a child process: 82 % of the costliest ten files' seconds are such W tests, and 97 % of all
test-seconds are in files that build one. It is further along than seldon was: 74 to 78 % of new test files are
heavy from the first week, against seldon's 9 % rising to 49 %.

**First seam, with the seconds behind it:** the generator-currency checks. 24 tests, 571.6 s (38 % of the suite),
re-run four generators' `--check` from test files other than the generator's own, each paying a ledger replay. One
check per generator, run once (and only when that generator's inputs changed), covers what the 24 assert. This is an
inspection that a shared check could run from a declared list of generators (section 6). Second, the §15.8 kill
harness copied per driver: 27 files, 658 s; squiddy already carries the form and its MockClient.

## 6. Who should own each file (ADDENDUM 01 items A and B)

`book_ownership.csv`: 527 rows, every file under `tests/` (95) and `scripts/` (432, recursively; the coordinator's 72
counted top-level entries, of which 65 are task directories). Totals (`data/book_ownership_totals.md`):

| class | where | files | lines | test-seconds | share of suite test-seconds | share of gate median wall (1,461 s) |
|---|---|---:|---:|---:|---:|---:|
| machinery | tests | 52 | 10,848 | 763.9 | 50.3 % | 52.3 % |
| inspection | tests | 9 | 1,000 | 221.4 | 14.6 % | 15.2 % |
| product | tests | 11 | 1,230 | 360.5 | 23.7 % | 24.7 % |
| residue | tests | 23 | 4,142 | 173.2 | 11.4 % | 11.9 % |
| machinery | scripts | 140 | 25,901 | | | |
| inspection | scripts | 18 | 2,448 | | | |
| product | scripts | 18 | 2,462 | | | |
| residue | scripts | 256 | 37,686 | | | |
| **all** | | **527** | **85,717** | 1,519.0 | | |

Scripts carry no test-seconds of their own; their cost shows in the tests that run them. A file is classed by most of
its tests; 289 of the 360.5 "product" seconds are the generator-check children in `test_ctai057/065/066`, which are
inspection by what they do. Read by what runs, **product checks are under 5 % of the gate**: about 71 s of 1,519.

- **Machinery (192 files, 36,749 lines, half the gate):** fetching, admitting, extracting, checkpointed judge loops,
  resolving seeds, routing an inbox, installing a release. The five clearest duplicates of an existing unit:
  `scripts/ctai004/verify.py` (830 lines) against seldon `scripts/sel036/resolve.py` and squiddy
  `tools/resolve_candidates.py`; `scripts/ctai005/extract_in_order.py` against `squiddy extract --graph G --all`;
  `scripts/egress.py` and the `ctai009/common.py` Fetcher against `squiddy.egress`/`squiddy.calls`; the
  `ctai007`/`ctai050` inbox family against factory `scripts/inbox_route.py`; `ctai011/screen.py` against
  `squiddy.shelf_screen`. Most machinery sits in task-numbered directories and is imported by later tasks: live code
  under a task's name.
- **Inspection (27 files):** generated pages current, manifest entries well-formed, release carried, chapter traces
  complete. Each belongs to a check that runs against any product: squiddy's `python -m squiddy.conformance run`
  (stage 15 of `squiddy build`) and `squiddy.manifest_validate` for the graph; a "generated files current" check
  driven by a declared generator list, which no unit has today.
- **Product (29 files, 3,692 lines):** the Chapter 1 points, screen and questions, the chapter plan, the course
  pilot kit, chapter configs, `build_pdf.sh`. These name this book's chapters and points; most could be data read by
  a shared check (the readers say which in each row's reason).
- **Residue (279 files, 41,828 lines; 23 test files, 173 s):** a test or script that proves one task's one-time
  change: a named manifest entry retired, a task's Network line, a seed list, a probe. Two generated seed files alone
  are 15,129 lines. 30 scripts are marked SPENT. Each row gives its evidence.

## 7. What today decides that a product repository has its own gate and suite (ADDENDUM 01 item C)

From seldon's code and decisions, not from the addendum:

1. **AD-034-R26** (register `docs/decisions/register/00366_seldon-ad-034-r26_accept.yaml`, amended by `00472_…_amend`
   under AD-034 ADDENDUM 15): a branch merges only on recorded gate evidence; "with none of these the round runs the
   project's `dispatch.gate_command` in the worktree and merges only if it passes; **a project with no gate command
   blocks the task `ungated`**". So any repository the dispatcher merges for needs a gate command.
2. **The config key `dispatch.gate_command`**, validated at `seldon/core/dispatch.py:1536-1539`. No default:
   `seldon dispatch adopt` writes it only when answered (`seldon/core/adopt.py:147-148`) and `seldon project new`
   only with `--gate-command` (`seldon/commands/project.py:131-132`). Nothing in seldon says what the command should
   run; it is a shell command the project names.
3. **CTAI-024** (2026-11-28, filed by factory OODA-039 from SEL-062's RESULT, which found the book's returns blocking
   `ungated`) declared `gate_command: <squiddy venv python> -m pytest tests/`, governed by AD-034-R26 and
   `~/GitHub/CLAUDE.md` section 5, in "the form of aacps-ai-policy's and factory's `seldon.yaml`", and "no new
   decision". The suite it gated was 54 tests.
4. **The Stop gate** (AD-034-R26's "a Stop gate that passed after running at least one check"): a dispatched
   session's task-file `check:` lines and its scoped tests are evidence. Sessions working inside the book apply
   section 5 ("Every feature has tests") by writing `tests/test_ctaiNNN.py` for each task's change. That is where
   the residue class and the task-named files come from.
5. **AD-034-R30 and R38** (slices; where a project declares slices, its full suite runs on main on a schedule) and
   **R41** (completion on a full gate) are per project: each repository's suite is the unit they schedule.
6. **squiddy decides none of it.** Its shared checks (`python -m squiddy.conformance run --graph`,
   `squiddy.manifest_validate`, stage 15 of `squiddy build`) run against any graph, but no squiddy decision gives a
   consumer a suite; the book only borrows squiddy's interpreter for its own.

So nothing decided that a product has a suite of its own. R26 required *a* gate command, every product copied the
first one's form (the whole local `tests/`), and section 5, applied inside a product, filled it.

## 8. What the record shows a product repository needs checked at merge (ADDENDUM 01 item D)

Not a design; what the classes above show.

- **Needs checking at merge:** the product's own data against the shared standards: graph conformance, manifest
  integrity, release integrity, generated files current (inspection, about 15 % of today's gate by file class and
  most of the 38 % in generator checks by what runs). And the few product facts that are not yet data (about 5 %).
  Both are checks the machinery should run against any product, given the product's declared data.
- **Does not need checking in the product at merge:** machinery tests (half the gate). They test code that belongs in
  squiddy, seldon or factory and should run in that unit's gate, once, not in every product that copied the code.
  Residue (11 % of the gate, 279 files): it checks one-time states that no later change can break.

## 9. Filing

One `**Kind:** filing` was filed into the book with `seldon cc file` reporting sections 1 to 6 (see the RESULT for
its name). It designs no fix.
