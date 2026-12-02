# RESULT: SEL-097, a precedes edge says its kind (reads, writes or order), a writes pair is held apart but not ordered, and the merge records whether the two write sets met

**Task:** `11da0b83`. **From:** factory OODA-173, from SEL-093's RESULT and AD-034 ADDENDUM 22 section 4 item 1.
**Builds:** AD-034-R48. **Rules:** nothing new. **Branch:** `worktree-tingly-frolicking-shell` (commits `441f1dd3`
Part A, `718385ff` Part B, and this RESULT's commit).

Recall used: seldon:2026-12-01_SEL-093_exclusivity_is_derived_from_measured_write_sets_and_a_precedes_edge_says_its_kind_the_design_from_factory_dn012_RESULT, seldon:AD-034-R48, seldon:AD-029, seldon:AD-038-R45, seldon:AD-037-R9

(SEL-093's RESULT said the finish record drops `writes` and that a merged task's exact write set is the reflog's
fast-forward `old..new`. So the merge record measures the other endpoint that way, with no new field on every
finish. R48 is the specification. AD-029's finish-to-start is kept for `reads` and `order`, and its DAG guard is kept
for every kind. AD-038-R45 made the Part B controls real dispatcher passes. AD-037-R9's hold is why those tests stand
in for an opt-in record, as `tests/test_dispatch_parallel.py` does, and change no project's `max_parallel`. The
SEL-054 RESULT and AD-034-R49 were read and did not change the approach. The arnold hit shares words only.)

## First step

- No `*SEL-097*ADDENDUM*.md` exists, so the base task stands.
- I read the following in full: AD-034 ADDENDUM 22 (section 1 item 8, sections 3 and 4), SEL-093's RESULT, AD-029's
  `precedes` declaration, `seldon/core/precedence.py`, `seldon task precede`, the After header in `cc register`, and
  c2, `plan_launches`, `_tasks` and `_merge` in the dispatcher.
- Both premises held at launch. ADDENDUM 22 is on main. The spend check is the dispatcher's.

## Part A: the kind on the edge and in the After grammar

- **Schema.** `seldon/domain/research.yaml` 0.4 to 0.5. `precedes` declares `kind` with `values: [reads, writes,
  order]` and `default: order`. The property is not required, so every existing edge stays valid. The loader's
  `PropertyDef` gained `values` and `default`: a default outside the values is refused at load, and an edge write
  whose value is outside `values` is refused by `validate_relationship_properties`. That one validator covers every
  writer: CLI, MCP and `link create`. `tests/test_domain.py` pins the version at 0.5 or later and pins the
  vocabulary.
- **Code names.** `seldon/core/precedence.py` defines `KIND_READS`, `KIND_WRITES`, `KIND_ORDER`, `EDGE_KINDS` and
  `KIND_DEFAULT`, and a test pins them to the YAML. `edge_kind(stored)` reads a missing kind as `order`.
  `PrecedesEdge` carries `kind` and `effective_kind`, and `read_edges` reads `r.kind`.
- **Writing.** `add_chain(kind=...)` stores the kind on each edge it writes. `None` stores nothing, which reads as
  `order` and is the same as before. If a pair already exists with a different effective kind, the call is refused
  and names the stored kind and the `unprecede` fix; it is not reported as "already recorded".
- **The After grammar.** `D.parse_after` accepts `<ref> (reads|writes|order)` on each entry and returns
  `edge_kinds`. A bare entry maps to None. These are refused, naming the entry:
  - an unknown kind (`'c_d (later)' names kind 'later'`);
  - one ref given two kinds;
  - a `writes` kind on a cross-project ref. That ref is another repository, which shares no path with this one; it
    is stored as a wait, not an edge, and `reads` and `order` are accepted on it.

  `AFTER_GRAMMAR` states the kinds. `cc register` resolves `(id, kind)` pairs (`read_after_edges`) and writes each
  kind through `write_after_edges`, which still uses the one writer, `add_chain`. The register output shows the kind
  beside each predecessor.
- **Commands.** `seldon task precede --kind reads|writes|order` and `seldon task chain --kind` use a `click.Choice`,
  so an unknown kind is refused by the option. The MCP tool `seldon_task_precede(kind=...)` is the twin.
- **Existing edges are read, not rewritten.** No migration was written.
- **Readiness surfaces.** `task list`, `seldon go`, the briefing and the start warning in `transition_warnings` read
  `precedence_view`. There, a `writes` successor is not reported as waiting, which agrees with c2; the edge is still
  in `pairs` and still drawn in chains.

`check: python -m pytest tests/test_sel097_precedes_kind.py tests/test_domain.py -q`: 51 passed (run
`-p no:randomly` before the Part A commit, Neo4j live).

## Part B: the planner, c2 and the merge record

- **c2.** c2 is now `D.c2_criterion(preds)`, and `evaluate` calls it. A `writes` predecessor is not waited on.
  `reads`, `order` and edges with no kind are waited on as before. The criterion gains `writes_not_waited` only when
  a `writes` predecessor exists, so a task without one records c2 byte for byte as before.
- **What the pass reads.** `_tasks` reads each predecessor's edge `kind`. It also reads `writes_with`: every task a
  `writes` edge joins to this one, in either direction, because a running partner is `in_progress` and is no longer a
  row that could carry the edge itself. `evaluate` copies `writes_with` into the row only when it is non-empty.
- **The planner.** `plan_launches` checks first, for every row including lane rows, whether a `writes_with` partner
  is running or was already chosen this pass. If so, the row is deferred as `writes_edge` (`D.DEFERRED_WRITES_EDGE`)
  and keeps what it declared, as every waiting candidate does. A waiting partner holds nothing back, so the first of
  the pair in FIFO order that is otherwise free goes first.
- **Serial dispatch** (`max_parallel: 1`) needed no change. c6's one claim already never runs two at once, and with
  c2 skipping `writes`, either task may go first.
- **The merge record.** This is new: `seldon/core/edge_writes.py`. Once before the rounds, `_merge` reads every
  `precedes` edge of the merged task, in either direction, and the other endpoint's measured write set. That set is
  measured the way SEL-093 measured it:
  - merged: the fast-forward `old..new` from the dispatch branch's reflog, found by its `merge.commit`;
  - blocked with its branch kept: the diff from the kept branch's fork with its launch base;
  - otherwise, unmeasured with the reason.

  After the fast-forward, `merge["edge_writes_met"]` lists one row per edge: `{from_id, to_id, kind, other_source,
  met, common | why}`. Union paths are removed from both sides first. It goes out in `dispatch_finished`.
  - Each edge is recorded at both endpoints' merges. At the first merge the other side is usually unmeasured
    (`met: null`); at the second it is measured. The audit against SEL-093's 54% reads the measured rows.
  - A task with no edge reads nothing more and its record is unchanged.

**Planted controls.** These are in `tests/test_sel097_writes_edge_dispatch.py`. The pass tests are real `seldon
dispatch once` runs on the parallel scaffold: real supervisors, real git, the stub `claude`, zero model calls.

1. **A `writes` pair never runs at once.** `a` and `b` declare disjoint Touches, so with no edge they launch together;
   the planner's control-of-the-control test shows this. With `a -writes-> b`, pass 1 launches only `a` and prints
   `b waits (writes_edge) on a`, and `b` runs on the next pass. The marks show `a.end <= b.start`. The merge records
   are exact:
   - at `a`'s merge: `met: null, why: "no dispatch_finished"`;
   - at `b`'s merge: `other_source: reflog_fast_forward, met: true, common: ["shared.txt"]`.
2. **Either one launches first.** `b`, the successor, is queued first. It launches, and its launch record's c2 is
   `ok` with `writes_not_waited: [a]`. On the next pass `a` waits `writes_edge` on the **running** `b`; this read
   goes through `writes_with` from `a`'s side. `a` runs after `b`.
3. **An unkinded edge behaves exactly as today**, and so do `order` and `reads` (parametrised). `b`, queued first,
   is held on c2 until `a` completes. No `writes_edge` appears anywhere. `b`'s launched c2 is exactly
   `{"predecessors": 1, "unsatisfied": [], "ok": true}`, and neither row carries `writes_with`.
4. **The planner and c2 tested directly.** For the planner:
   - either order goes first;
   - a running partner holds the other back in both directions;
   - a waiting partner does not hold back a third task;
   - a lane slot cannot run a pair together.

   For c2, each kind is tried, including None. For the merge record, `met` is tried on measured, union-only and
   unmeasured rows.

**The serial transcript is unchanged.** `tests/fixtures/dispatch_serial_transcript.txt` is not in this branch's diff,
and `tests/test_dispatch_serial_transcript.py` passed against it.

`check: python -m pytest tests/test_sel097_writes_edge_dispatch.py -q`: 18 passed in 90 s.

**Red proof, and its limit.** The controls were not run against main's code, because they import
`seldon.core.edge_writes`, which does not exist there. That would be an ImportError, not a red. The red side is
carried by:
- `test_planner_without_the_edge_the_same_two_launch_together`: the same rows without `writes_with` both launch;
- the unkinded-edge control: the same layout, held on c2 instead.

**Pins updated.** One existing test pinned the very thing R48 changes. `tests/test_precedence.py::
test_domain_declares_an_optional_reason_property` asserted `{"reason"}` is the property set. It now asserts
`{"reason", "kind"}`, both optional.

## Full suite

`python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6` was run twice in this worktree,
with Neo4j live:

- **Run 1** (Part B committed): 1 failed, 4671 passed, 8 skipped, in 26 min 48 s. The failure was
  `tests/test_moving.py::test_tasks_leaves_future_out_unless_asked`, `KeyError: 'writes_with'`. Its fake driver
  returns rows shaped like the old `_tasks` query. The real query returns `writes_with` on every row (empty when
  there is no edge), so the fake's rows now carry it too (commit `83606aa9`). The code was not made to tolerate a
  missing column.
- **Run 2** (after the fix): **4672 passed, 8 skipped, exit 0**, in 36 min 18 s.

## What was not done (the task's What NOT to do, and scope)

- No `dispatch.concurrency: optimistic` and no kept-branch hold (SEL-098).
- No project's `max_parallel`, `Exclusive` default or `dispatch.resources` was changed. The pass tests stand in for
  AD-037-R9's opt-in record only inside the test process.
- No existing edge was rewritten.
- **Not done: c18, the OODA check-in gate.** It still reads every completed predecessor, `writes` included
  (`D.ooda_waits`). A `writes` predecessor that finished first can therefore still hold its successor for the
  coordinator's check-in. R48 names only c2, so c18 was left as it is. A later task should decide whether a `writes`
  edge should trigger a check-in at all.
- `edge_writes_met` reads the whole event store once per merge, and only for a task that has an edge. The cost was
  not measured; the store is read the same way elsewhere in `_merge` (`GP.main_red`).
