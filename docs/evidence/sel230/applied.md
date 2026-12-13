# SEL-230: what factory's FAC-386 return asked of seldon, and what was found applied

Read 2026-12-13T04:58Z from the live record. The readings were made with SEL-164's scripts, unchanged:
`docs/evidence/sel164/tools/filing_state.py` and `docs/evidence/sel164/tools/placement.py`. Run them from `/tmp`, with
seldon's `.env` reachable through `$SELDON_PRIMARY_CHECKOUT`.

## 1. The filing is closed, and FAC-386 carries its answer

`filing_state.py seldon-factory 000205ed 92929b65`:

| artifact | state | carried |
|---|---|---|
| `000205ed` filing from seldon, the event-store cut-over in every repository after SEL-096 | `completed` | `closed_by_return: seldon:cc_tasks/2026-12-06_SEL-164_…_seldon_b.md`, `closed_by_task: factory:e5e311c8-…` (FAC-321) |
| `92929b65` FAC-386 | `completed` | `answers_external: factory:000205ed-…` |

The return asks seldon to close the filing for aacps-ai-policy and critical-thinking-ai. The filing has one state for
all its repositories, and SEL-164's return closed it on 2026-12-09. Its remaining scope was then held by factory's plan
W2, and FAC-386 is that W2 work. There is no per-repository state to close in seldon's graph or in factory's. What is
left is to record that the two repositories are now held by jobs, which this file does.

## 2. FAC-386 is on factory's main, and its first job is waiting behind a stop file

- `git -C factory merge-base --is-ancestor 966d442b main` succeeds, so the commit is on main.
- `factory/scripts/quiet_window.yaml` holds the four jobs in the order the return gives:
  `fac386-cut-over-aacps-ai-policy` (line 327), `fac386-reading-aacps-ai-policy` (409, +2 days),
  `fac386-cut-over-critical-thinking-ai` (486, +2 days after that reading) and `fac386-reading-critical-thinking-ai`
  (500, +2 days).
- `factory/state/quiet_window.jsonl` has one `fac386` row:
  `{"at": "2026-12-12T07:18:46Z", "event": "draining", "job": "fac386-cut-over-aacps-ai-policy", "why": "held: a stop
  file is already there and is not this cordon's (held by the factory coordinator, Desktop thread FCT-22, 2026-12-10
  …)"}`. The job has not run. It waits behind a stop the factory coordinator wrote, which the runner does not lift
  (factory F-026). That hold is factory's, and so is the judgment of each job's `done` or `failed`.

## 3. Where each store lives now

`placement.py`:

| repository | `event_store.placement` | `seldon_events.jsonl` tracked | `refs/seldon/events` |
|---|---|---|---|
| seldon | `common_dir` | no | `06942996` |
| factory | `common_dir` | no | `7d3887d8` |
| hazbrief-mcp, squiddy, critical-thinking-ai, aacps-ai-policy, ai-readiness-kg, icsp_notebook | unset (`working_tree`) | yes | none |

So no consumer has been cut over yet. That agrees with section 2.

## 4. What is still open, and the record that holds each

| repository | held by | state on 2026-12-13 |
|---|---|---|
| aacps-ai-policy | factory job `fac386-cut-over-aacps-ai-policy`, 1st | draining, held by the coordinator's stop file |
| critical-thinking-ai | factory job `fac386-cut-over-critical-thinking-ai`, 2nd | waits on aacps-ai-policy's reading |
| squiddy | filing `1191b3f8` in `seldon-squiddy` | `proposed` |
| ai-readiness-kg | filing `aea6024d` in `seldon-ai-readiness-kg` | `proposed` |
| icsp_notebook | seldon's own filing `b25650cd` in `seldon-seldon-self`, `cc_tasks/2026-12-12_filing_from_factory_the_event_store_cut_over_in_a_project_with_no_dispatch_block_dies_with_a_traceback.md` | `proposed`; no seldon task cites it yet |
| hazbrief-mcp | factory's F-062 order | not rehearsed |
| arnold | none needed | tracks no store |

Every repository has a record that holds it, so no new filing is made here. Seldon's answer to `b25650cd` decides
whether icsp_notebook gets a job, and it is a seldon task of its own. This return does not answer it, because it
changes `seldon events cut-over` and this task touches only `docs/evidence/sel230/`.
