# SEL-093: exclusivity is derived from measured write sets, not declared by guess, and a precedes edge says what kind it is: the design, from factory DN-012's week of records

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-01. **Authored by:** factory FAC-155 (dispatched session), under its step 5. A report from projects in use (F-030 item 4): the week's waiting in five repositories, measured.
**Governing:** AD-029 (task precedence), AD-034 and SEL-004 decision 1 (Exclusive and Touches are declared; "the scheduler never infers it"), AD-037-R9 as amended by AD-037 ADDENDUM 10 (item 3: Touches governs how far, not whether), AD-038-R40 and R41 (the coordination lane and its enforced writes), AD-036 (R1, R4: the note carries External and Internal prior art with receipts).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.9M tokens. Basis: SEL-075 (a ruling with an addendum and prior-art receipts) was estimated at 0.8M; this adds one zero-token measurement script over five event stores.
**Network:** none
**Exclusive:** no
**Touches:** docs/design/, docs/decisions/, docs/evidence/sel093/, scripts/sel093_write_sets.py, scripts/sel093_write_sets.toml
**Parts:** A 0.4, B 0.6.
**Premises:**
- premise: seldon's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project seldon --unit seldon_sessions --stop-only | at: launch
- premise: factory DN-012 is on factory's main | check: sh -c "ls /Users/brock/GitHub/factory/docs/design/*DN-012_what_runs_in_parallel*.md" | at: launch

Glob and read every sibling `*SEL-093*ADDENDUM*.md`. Read first, in full: factory
`docs/design/2026-12-01_DN-012_what_runs_in_parallel_and_what_in_series_is_decided_from_a_dependency_and_blast_radius_graph.md`
and its table `docs/evidence/fac155/what_waited_on_what.md` (factory, read only); the comment above `HEADER_EXCLUSIVE`
in `seldon/core/dispatch.py`; AD-029; AD-034 §6; AD-037 ADDENDUM 10; AD-038 ADDENDUM 16.

## Why

Factory DN-012 measured the week 2026-11-24 to 12-01 in every registered repository: 1,752 task-hours of waiting to
launch. 65% of build launches (267 of 408) declared `Exclusive: yes`; where `Exclusive: no` was declared, 80 of 116
merges (69%) wrote outside the declared `Touches`. A list-scheduling replay of the same attempts gave: two slots with
the declarations as they are, 7% less waiting; two slots with conflicts decided only by overlapping write sets, 32%
less. Authors declare exclusive because they cannot know a task's write set before it runs, and the merge already
computes that write set every time (`undeclared_writes` is its part outside `Touches`). The 259 `precedes` edges filed
in the week carry no kind; 72% say only "declared in the task file's **After:** header", so a same-file edge cannot be
told from a reads-its-output edge. Held prior art (Feldman 1979; Mokhov, Mitchell and Peyton Jones 2018;
Ananthanarayanan et al. 2019) is quoted in DN-012's Prior art section.

## Part A: the write sets, measured

1. A script `scripts/sel093_write_sets.py` with its settings in `scripts/sel093_write_sets.toml`, zero tokens, over
   the five dispatching repositories' `seldon_events.jsonl` (seldon, factory, squiddy, hazbrief-mcp,
   critical-thinking-ai; read only outside seldon): for every merged or merge-blocked task in the last 14 days, its
   actual write set (declared `Touches` plus `undeclared_writes`, or the branch's diff where the record holds it),
   split into the task's own paths and paths another task in the window also wrote.
2. From that: the shared paths ranked by how many tasks wrote them (DN-012 found the kit's graph directories, corpus
   manifests, append-only ledgers, `decisions.md`, `seldon/commands`, `seldon/core`), and for each pair of tasks that
   ran or would have run together, whether their measured write sets overlapped. Count the rebase conflicts and
   merge blocks the record holds against that overlap.
3. Write `docs/evidence/sel093/write_sets.md`.

Acceptance:
- `check: test -f docs/evidence/sel093/write_sets.md` passes.

## Part B: the design

1. Write a design addendum under `docs/design/` (AD-034 or AD-037, whichever owns the concurrency headers by the
   register; the file name says "measured write sets") that decides, on Part A's data:
   - whether a task's exclusivity is derived from its proposed write set (its own paths, plus the repository's named
     shared resources, plus what tasks of its kind wrote) rather than defaulting to `yes`, and so whether SEL-004
     decision 1 is amended or kept, with the reason either way;
   - whether a kept branch holds its write set until it lands, so a replay does not wait while main edits its files
     (DN-012 section 5: CTAI-043's conflicts grew 0, 2, 8 across its waits);
   - whether a `precedes` edge carries a kind (reads its output / writes the same paths / order only), and how a
     same-paths edge becomes a conflict instead of an order;
   - what each repository declares under `dispatch.resources` for its shared paths.
   It names the implementation task(s) it plans and files none of them.
2. Run `seldon prior-art verify` on the addendum until it passes.

Acceptance:
- `check: sh -c "ls docs/design/*measured_write_sets*.md"` passes.

## What not to do

- Do not change any project's `max_parallel`, any `Exclusive` default, or `plan_launches` here; this task decides and
  plans.
- Do not write to factory, squiddy, hazbrief-mcp or critical-thinking-ai.
