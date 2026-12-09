# SEL-142 decision: finished work waiting to land goes first under `declared` too

**Date:** 2026-12-05. **Task:** SEL-142 (`5c1ea701`), answering factory filing `4584424b`
(`cc_tasks/2026-12-02_filing_from_factory_a_task_registered_to_land_a_kept_branch_queues_behind_work_that_has_not_started.md`).
**Decided by:** the task session, on the grounding below (operator doctrine: decide, log, move; the operator may
override). **Rule:** AD-034 ADDENDUM 30 (`docs/design/AD-034_ADDENDUM_30_finished_work_waiting_to_land_goes_first_under_declared.md`),
an amendment of AD-034-R46.

## 1. The question (filing item 1)

Whether, under `dispatch.concurrency: declared` as well as `optimistic`, finished work waiting to land goes first among
build launches: (a) the redrive of a task whose kept branch exists, and (b) a task registered to land one (Part B's
`lands` edge).

## 2. Answer: yes

Both classes go first among build launches, FIFO by `created_at` among themselves, behind the coordination lane
(AD-038-R40). A project with neither orders exactly as before (DN-006 decision 9's FIFO). `optimistic` keeps SEL-098's
reading unchanged (`optimistic.redrive_first`, R46: a kept branch that holds a path).

## 3. Grounds

### 3.1 The measurement (factory's, as the filing and the task state it)

- Factory DIAG-003 (`docs/evidence/diag003/who_ended.md` in factory): 41 merge blocks over 14 days in nine
  repositories; for the 33 whose work landed, block to landing sums to **521.6 h** against **284.2 h** to the first act.
  A red gate's median is 0.52 h to the first act, 3.50 h to the next launch, 6.58 h to landing. More than half of the
  time from block to landing is queueing after someone already acted.
- squiddy REVIEW-006-F1: blocked 07:22:53Z with its work finished, replay registered 07:45:01Z, then four tasks
  registered earlier (none started before the block) launched first; 10.7 h after the block the replay had not launched.
- seldon SEL-099: redriven 14:18:19Z, launched 17:52:51Z, blocked `rebase_conflict` on `seldon.yaml` at 18:03:06Z,
  because main changed that file during the 3.6 h wait.
- Factory FAC-155 ADDENDUM 01 section 3: conflicts grow **0, 2, 8** with each wait. Waiting does not only delay a
  finished branch; it makes landing it more expensive (rework), which is the cost the order removes.

These numbers are factory's records, read by the filing's author and by OODA-276 when it wrote this task; this session
did not re-derive them (factory's tree is another repository and this task's Network is `none`; the task forbids
writing factory files). They are cited, not re-measured.

### 3.2 Prior art, and what was verified

- **Shortest remaining processing time (SRPT).** Schrage, L. (1968), "A proof of the optimality of the shortest
  remaining processing time discipline", *Operations Research* 16(3), 687-690; Schrage, L. and Miller, L. W. (1966),
  "The queue M/G/1 with the shortest remaining processing time discipline", *Operations Research* 14(4), 670-684. The
  result: on a single server, serving the job with least remaining work first minimises the number in system at every
  instant, hence mean time in system. A finished, kept branch has the least remaining work of any queued task (its
  build is done; what is left is a rebase, a gate and a merge).
  **Verdict: not verified against a held copy.** Searched: `seldon prior-art search --library` for "shortest remaining
  processing time single server queue mean response time" on 2026-12-05 (graph `seldon-biblio`, release
  `seldon_biblio_graph_20261111_sel037_2026-11-11.json` sha256 `076422bb8382...`; shared `library`, release
  `library_graph_20261203_sq178_relocate_2026-12-03.json` sha256 `c290ca440795...`): no row is Schrage's or about SRPT
  (the nearest is a scheduling survey row naming SPT/LPT dispatch rules, `lesson:2026-02-22_arXiv_2502_18836#p8`).
  Wintermute was refused at the tool gate (`network_refused`, the task's Network is `none`), and no web search was
  possible. The citations above are stated from memory, as the filing's were; the bibliographic details are the
  standard ones but are unchecked here. Factory or a networked task should verify and ingest them (see the RESULT's
  "For factory").
- **The non-preemptive form applies, not SRPT itself.** The dispatcher never preempts a running launch, so the
  applicable optimum is the non-preemptive shortest-processing-time rule (Smith, W. E. (1956), "Various optimizers
  for single-stage production", *Naval Research Logistics Quarterly* 3(1-2), 59-66: SPT minimises mean flow time on
  one machine with all jobs present). Also from memory and unverified, on the same search. The direction is the same.
  Neither result needs exact remaining times, only the ordering "finished work is shorter than unstarted work", which
  holds by construction.
- **List scheduling** (Graham 1966/1969; Coffman 1972), held by factory and used in its DN-012, where a critical-path
  priority was declined on a replay that kept FIFO order and **did not model conflicts** (DN-012 section 8). This
  decision differs exactly there: FAC-155's 0, 2, 8 is the conflict cost DN-012's replay left out. Not re-read here.
- **Kanban's pull rule, downstream withdrawal** (Sugimori, Kusunoki, Cho and Uchikawa 1977, "Toyota production system
  and Kanban system", *International Journal of Production Research* 15(6), 553-564). In the paper's words, p. 555:
  "Toyota adopted a reverse method of 'the following process withdrawing the parts from the preceding process' instead
  of the 'the preceding process supplying the parts to the following process'." New work starts only to replace what
  downstream has withdrawn: the same direction as this ruling. Held by factory (`corpus/admission/fac20_dispositions.yaml`
  id `sugimori1977tps`; `corpus/inbox/sugimori1977tps.pdf`, FAC-137) and read by factory FAC-286 from that held copy on
  2026-12-05; see factory `docs/evidence/srpt_works/verdict.md`, statement 5.
- **Factory's verdict on the three closed works** (factory FAC-286, `docs/evidence/srpt_works/verdict.md`): the
  bibliographic details of Schrage 1968, Schrage and Miller 1966 and Smith 1956 hold against both their OpenAlex and
  Crossref records. No open copy of any of them exists, so their statements above stay **not verified against a held
  copy**. Precision note: Schrage and Miller 1966's abstract is the M/G/1 analysis of SRPT (transforms of the waiting
  and time-in-system distributions, compared with other disciplines); the optimality result above rests on Schrage 1968.
- *Erratum 2026-12-09 (SEL-200, filing `4f82a76a`):* the Sugimori item above earlier read **Kanban's "finish before
  start" pull rule**, with the phrase in quotation marks as if the paper's, and said the paper was "not read for this
  decision". The phrase is not in the paper; its rule is now quoted from p. 555 with pages 553-564, and the reading is
  factory's. The line on factory's verdict for the three closed works was added. No verdict and no ruling changed.
  Record: `docs/evidence/sel200/what_changed.md`.

### 3.3 Against DN-006 decision 9 ("FIFO and nothing else, unless measured")

DN-006 decision 9 refuses a priority value nobody measured. This is not an author-set priority: both classes are
measured facts read each pass (a `dispatch_finished` record and the existence of `refs/heads/<branch>`; a `lands` edge
written at registration from a header the registration resolves). It is decision 9's "unless measured", the same
standing AD-034-R46 already has under `optimistic` and AD-038-R40's lane has: a class named once, not a value per task.

## 4. What was built (Part A)

- `seldon/core/dispatch.py` `finished_first(events, landing, branch_exists)`: a task whose newest `dispatch_finished`
  did not land and names a branch that still exists, plus every task in `landing`.
- `seldon/commands/dispatch.py` `_redrive_first(project_dir, cfg, driver, database)`: under `optimistic`, SEL-098's
  `optimistic.redrive_first` unchanged; under `declared`, `finished_first` over the store, `filing.landing_tasks` (open
  tasks with an outgoing `lands` edge) and `git rev-parse --verify refs/heads/<branch>`. `fifo`'s `first` takes it,
  so every pass and status view reads one order (AD-038-R46's evaluation stage).
- Tests: `tests/test_finished_work_lands_first.py`.

## 5. Part B's header form (SEL-142 ADDENDUM 01 amendment 1): option (b)

`**Lands:** <task number, 8-hex id or cc_tasks stem>` is kept, and `Lands` is added to
`filing.SUPERSEDES_HEADERS_DEFAULT` (and always read, even where `filings.supersedes_headers` names other labels), so
two open tasks landing the same blocked task are refused `work_taken` exactly as two replays are. Refs resolve with
SEL-138's resolver (`filing.resolve_ref`, factored out of `work_refusal`, not a second one).

Why (b) and not (a), using `**Replays:**` as the lands header: SEL-138 defined `Replays` with no condition on the
replayed task's state (no seldon task file carries the header yet, read 2026-12-05; SEL-138's tests and factory's
filers are its users). Part B's refusal ("a lands header naming no blocked task is refused") applied to `Replays` would
refuse files `work_refusal` accepts today, retroactively narrowing SEL-138's header. A
separate word carries the stricter meaning (must name a blocked task; writes an edge) while sharing the one key, so it
cannot reopen filing 2af9ceb5's duplicate. `Replays` and `Supersedes` keep their meaning and write no edge.

The refusal `lands_not_blocked` sits in `filing.work_refusal`, on the path `register_task_file` already calls before
anything is created; `seldon/commands/cc.py` needed no change for it. The edge itself is written after the task exists,
so `cc.py` gained one call (`filing.lands_targets` then `filing.write_lands_edges`, beside the After edges); that file
is outside the task's Touches and is named in the RESULT.

## 6. Part C's actor rule

`seldon.config.resolve_cli_actor()`: the process's bound identity `SELDON_ACTOR` (non-empty), else `cc` inside a
Claude Code session (`CLAUDECODE`/`CLAUDE_CODE_SESSION_ID`), else `human`. The `task` writes and the `--actor` defaults
of `artifact create/update`, `events migrate-legacy-ids`, `link create` and `dispatch redrive` resolve through it; an
explicit `--actor` wins. Reading the actor from the store's earlier events of the same `session_id` was considered and
not built: the dispatcher hands its launch id to the session it launches as `SELDON_SESSION_ID`, so that store would
answer `dispatcher` for a session's writes, and the read would cost a full store parse on every CLI write.
