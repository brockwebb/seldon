# REVIEW-033: 391 changed lines of seldon's code merged since ec7196ee

**Task:** `cc_tasks/2027-01-02_REVIEW-033_review_391_changed_lines_of_seldon_code_merged_since_ec7196ee.md` (no addenda). **Date:** 2027-01-01.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-01 to F-04 (moved into `tests/` by SEL-401 and SEL-402; `findings.yaml` names them), and their red run, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `ec7196ee` (exclusive) to `324aa6a4`, an ancestor of `main` (exit 0): SEL-396, SEL-397, the graph name row of SEL-399 and the
  daily model lock.
- **Counted files:** 8 files, 391 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_m33/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 187,295 tokens and ran neither the suite nor subagents.
- **What it ran:** the 6 changed modules imported alone, and most of their changed functions on made-up cases, through `review_run.py`, with stand-ins for
  the graph.
- **What it only read:** `project_new`'s step order and `_print_plan`.

## How each finding was checked

The report's 15 findings became 9 rows. Its test findings (L4) and its two root-cause findings (L7-1, L7-2) are sources of the rows they belong to. Every line
was read in this checkout, whose code for the six changed modules is that of `324aa6a4`. F-01 to F-04 have tests, run on a real Neo4j test database where they need a graph: 9 cases,
all failing on this code.

**How often each has happened.** Read on 2027-01-01 in the event stores and graphs of the 24 directories under `~/GitHub` that have a `seldon.yaml`:

| Finding | On record |
|---|---|
| F-01 | No two projects name one database. One name is shared by four checkouts of the same project |
| F-02 | Not counted: a graph can be short of its log for other reasons, and six are, by 1 to 16 artifacts |
| F-03 | 3 passing whole gates on a tree with uncommitted files, all in hazbrief-mcp, the last on 2026-12-02. What they answered was not worked out |
| F-05 | 0 of 3,258 register files |

**Severity changed:** F-01, major to minor. It takes a name collision and a first init that found no Neo4j, and it has not happened. The other project's artifacts
can be made again from its own log. L4-1, its test, went with it.

**The reviewer's remedy for F-01 would have been wrong as written.** It asks init to refuse a graph that holds ids the log lacks. Every synced graph holds about 110
ontology terms that no log has, so 22 of the 24 directories would be refused. SEL-402 says to leave those terms out.

## Class

All nine are `other`. F-01 can mix two projects in one graph, and a rebuild here would empty it; both logs stay whole, and each graph can be rebuilt from its own. F-03 can
spend one re-gate too early, but no branch merges without a passing gate of its own. None spends without bound or undoes a decision of the operator. So
nothing was fixed here.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/commands/init.py:209` | When a first init found no Neo4j and another project already has a graph of the same name, init run again, as its own warning asks, says the database "was set up before", and `seldon project new` prints init ok. AD-026 says init refuses that graph in words. This project then writes into the other one, and a `seldon rebuild` here empties that graph. The old code missed it on a second run too, but did not ask for one. | fixed; test `tests/test_a_second_init_knows_whose_graph_it_found.py::test_f01_init_run_again_names_another_projects_graph` |
| F-02 | minor | CONFIRMED | other | `seldon/commands/init.py:180` | When the connection drops while the template tasks are written to the graph, the log holds all of them and the graph some or none. Later runs of init say the database was set up before and do not name `seldon rebuild`, or name it once only. The docstring calls the step safe to run again after any failure. SEL-397 wrote this down as left as it is. | fixed; test `tests/test_a_second_init_knows_whose_graph_it_found.py::test_f02_a_graph_short_of_the_log_is_never_called_set_up` |
| F-03 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:868` | A passing whole gate on a tree with uncommitted files is read as proof that main is green: it answers a red of main, spends a blocked branch's only automatic re-gate, and puts off the scheduled run. Amendment 72.2 took such a gate out of one reading (`own_reds`); `_green_reading` and `last_full_pass` still take it. The fault is older than this change. | fixed; test `tests/test_a_dirty_whole_pass_says_nothing_of_main.py::test_f03_a_dirty_whole_pass_does_not_make_main_green` |
| F-04 | minor | CONFIRMED | other | `seldon/commands/init.py:449` | A first `seldon init --force` that found no Neo4j cannot be finished by force: the warning leaves `--force` out of the command to run again, and a second run with it drops it without a word and refuses. | fixed; test `tests/test_a_second_init_knows_whose_graph_it_found.py::test_f04_force_reaches_the_database_step_of_a_second_init` |
| F-05 | note | CONFIRMED | other | `seldon/core/decisions.py:1262` | A pending record of another checkout whose bytes are not UTF-8 stops a closing with a traceback that names no file, and one whose `amends` is a mapping and not a list does not stop it. | wont_fix: recorded below the work bar (DN-016): no test was added, because no writer makes such a file: the register commands write UTF-8 and a list. Of 3258 register files in the repositories beside this one, 0 are of either kind. The first case still refuses the closing. |
| F-06 | note | CONFIRMED | other | `docs/design/AD-036_ADDENDUM_38_a_receipt_reaches_a_graph_by_its_former_name.md:17` | The note says squiddy will rename its graph to ai-ml-literature; seldon.yaml now says ai-knowledge-base-literature, and no design note says why. | wont_fix: recorded below the work bar (DN-016): no test was added, because a sentence in a note is not shown wrong by a test. The ruling, AD-036-R68, names no graph, and the reason for the new name is in the RESULT of SEL-399 and its commit 7738d34f. |
| F-07 | note | CONFIRMED | other | `docs/design/AD-026_init_templates.md:62` | AD-026 calls the template name in seldon.yaml informational. A second init now seeds the tasks of that template. | wont_fix: recorded below the work bar (DN-016): no test was added, because a sentence in a note is not shown wrong by a test. The docstring of `finish_database` says where the template comes from, and SEL-402 reads AD-026 and can amend it. |
| F-08 | minor | CONFIRMED | other | `seldon/commands/project.py:96` | When the init step of `seldon project new --dispatch --enable` is refused because the database could not be set up, the run still loads the plist and sets dispatch.enabled to true. | wont_fix: recorded below the work bar (DN-016): no test was added, because by reading only. SEL-397 decided that the other steps are still done and committed, the command names the refused step and ends with exit 1, and a second run finishes it. Before that change the step read `changed` and the dispatcher was switched on too. |
| F-09 | note | CONFIRMED | other | `README.md:15` | The README's Install ends at the test suite, with no first project of the reader's own. | duplicate: REVIEW-016 F-58 (docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml), and again in REVIEW-017, 018, 020, 021, 023, 024 and 032. |
<!-- findings-table:end -->
