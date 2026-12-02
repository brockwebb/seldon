# SEL-097: a precedes edge says its kind (reads, writes or order), a writes pair is held apart but not ordered, and the merge records whether the two write sets met

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** factory OODA-173 (the coordinator's check-in), from SEL-093's RESULT and
`docs/design/AD-034_ADDENDUM_22_independence_is_validated_on_measured_write_sets_at_the_merge_and_a_precedes_edge_says_its_kind.md`
section 4 item 1. A report from projects in use (F-030 item 4): factory DN-012's measured week of waiting.
**Why:** SEL-093 measured 323 `precedes` edges in 14 days; 67% cite only the After header, so a same-file edge cannot
be told from a reads-its-output edge, and every edge is finish-to-start. AD-034-R48 (accepted by SEL-093) rules that
an edge carries `kind`: `reads` (finish-to-start, as AD-029), `writes` (Bernstein's output dependence: never at once,
either first, the successor's c2 does not wait for the predecessor's completion) or `order` (finish-to-start); an edge
with no kind is `order`. This task builds R48. It rules nothing new.
**Governing:** AD-034-R48; AD-029 (task precedence, finish-to-start kept); AD-034 ADDENDUM 22 sections 3 and 4;
AD-038-R45 (a planted control for each limit).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 1.0M tokens. Basis: a schema field with a version bump, a header grammar in two commands, one planner
and one c2 change, one merge record and tests; below SEL-095's 1.2M for a dispatcher change with tests, as nothing is
ruled here.
**Network:** none
**Exclusive:** yes
**Parts:** A 0.5, B 0.5.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: SEL-093's addendum is on seldon's main | check: sh -c "ls docs/design/AD-034_ADDENDUM_22_*.md" | at: launch

Glob and read every sibling `*SEL-097*ADDENDUM*.md`. Read first, in full: AD-034 ADDENDUM 22 (section 1 item 8,
sections 3 and 4), SEL-093's RESULT, AD-029, and how `precedes` is held today (`seldon/domain/research.yaml`,
`seldon task precede`, the After header in `cc register`, c2 and `plan_launches` in `seldon/core/dispatch.py`).

## Part A: the kind on the edge and in the After grammar

1. `kind` on the `precedes` relationship in `seldon/domain/research.yaml`, values `reads|writes|order`, absent read
   as `order`; a minor version bump that `tests/test_domain.py` pins.
2. The After header accepts `<task> (reads|writes|order)` per entry in `cc register` (a bare entry is `order`, as
   today), and `seldon task precede --kind reads|writes|order`. An unknown kind is refused, naming the entry.
3. Every existing edge reads as `order`; no migration rewrites them.
4. Tests in `tests/test_sel097_precedes_kind.py`: the grammar parses each kind and a bare entry; an unknown kind is
   refused; `task precede --kind writes` records it; an edge with no kind reads as `order`.

Acceptance:
- `check: python -m pytest tests/test_sel097_precedes_kind.py tests/test_domain.py -q` passes.

## Part B: the planner, c2 and the merge record

1. c2 (the predecessor-complete criterion) skips a `writes` edge; `reads` and `order` keep finish-to-start.
2. `plan_launches` holds a `writes` pair apart: never launched while the other is running, either may go first.
3. The merge round records `edge_writes_met` for each edge of the merged task: whether the two tasks' measured write
   sets met (non-union paths), so R48's audit has its first numbers against SEL-093's 54% baseline.
4. Planted controls (AD-038-R45) in `tests/test_sel097_writes_edge_dispatch.py`: a `writes` pair never runs at once;
   either one launches first; an unkinded edge behaves exactly as today (the serial transcript fixture is unchanged).
5. The full suite passes (`python -m pytest tests/ -q`).

Acceptance:
- `check: python -m pytest tests/test_sel097_writes_edge_dispatch.py -q` passes.

## What NOT to do

- No `dispatch.concurrency: optimistic` and no kept-branch hold (SEL-098 builds those).
- No change to any project's `max_parallel`, `Exclusive` default or `dispatch.resources` (AD-034-R49).
- Do not rewrite existing edges to a kind.
