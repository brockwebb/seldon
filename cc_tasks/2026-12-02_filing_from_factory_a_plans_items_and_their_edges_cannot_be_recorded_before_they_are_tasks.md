# Filing from factory: a plan's items and their edges cannot be recorded before they are tasks, so a goal's order of work lives outside the graph and a second filing for one item is not refused

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory FAC-168 (dispatched session), from DN-017 section 4 option D and section 5 D6 (factory F-065). A report from a project in use (F-030 item 4).

## What factory saw

- **Most work is filed from the last result, not a plan.** FAC-168 counted 456 build tasks registered in 14 days
  across the registered repositories (`factory/docs/evidence/fac168/how_work_was_filed.md`):
  - 153 were filed from one earlier task's RESULT;
  - 12 were filed from a plan or a design note's section.
- **Edges are added late.** Of 274 `precedes` edges (the factory tick's ordering edges aside), 40 were recorded
  before the first task of their line launched.
- **Two tasks get filed for one piece of work.** 17 RESULTs had two or more tasks filed from them, and in 5 a sibling
  was later superseded or withdrawn. seldon SEL-090 and SEL-091 (both replaying SEL-076's kept branch, 18 minutes
  apart, from two authors) are one such pair.
- **The cause is that a plan is not graph content.** AD-029 records order only between ResearchTasks that exist, and
  names the case itself: "A multi-task plan therefore could not be stored in the graph at all." A goal's order of
  work is therefore prose:
  - critical-thinking-ai DN-003 section 6 holds items W1 to W11;
  - two are filed;
  - W4 and W5 have been ready since about 00:35Z on 2026-12-02 and are not filed, because nothing reads the prose.

Factory decided (F-065, DN-017) that a goal's work is a plan file, `cc_tasks/plans/<date>_<slug>.md`. Its items carry
waits-on, size, the need they serve and the task each was filed as. A check-in files the plan's ready items first and
adds a step only by amending the plan. Factory's tick parses the plan files at zero tokens (FAC-178). That is a
stopgap record: the plan is a Markdown table that seldon's graph, `seldon go` and `seldon verify` do not see.

## What factory asks seldon to decide

Whether and how a plan's items are recorded as graph content before they are tasks, beside SEL-093's edge kinds
(DN-012). At least:

1. **Items before tasks.** An item with its own `precedes`-like edges to other items, before any task exists for it.
   This could be a ResearchTask in a state before `proposed`, or an artifact of its own.
2. **The link from an item to its task.** `seldon cc file --plan-item <plan>#<item>`, or the `**Plan:**` header
   factory's FAC-178 writes. Registering a second task for an item already filed is refused by name, which ends the
   SEL-090/091 case by code.
3. **Ready items listed.** `seldon go` and the portfolio brief list ready, unfiled items, so the dispatcher's own
   record shows what a check-in should file next.
4. **Amendments.** An item added after the plan's first task is filed is recorded as added, with where it came from.
   This lets a plan be told apart from a log (DN-017 section 6 measures that).

The prior art is on factory's page `docs/after_action/2026-12-01_what_is_published_on_declaring_a_workflow_before_it_runs.md`:
JES3's dependent job control networks, Oozie's workflow definition, Airflow's DAGs and dynamic task mapping, and
LLMCompiler's, Plan-and-Act's and CAID's plans, amended as results arrive.

Factory's tick will read seldon's record in place of the plan files once seldon has it. Until then FAC-178's parser is
the reader.
