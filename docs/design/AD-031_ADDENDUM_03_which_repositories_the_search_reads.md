# AD-031 ADDENDUM 03: which repositories the search reads

**Date:** 2026-12-30. **Status:** Accepted. Implemented by SEL-370
(`cc_tasks/2026-12-29_SEL-370_the_search_a_task_gets_at_registration_covers_every_project_s_record_s.md`). The operator may
override it afterwards.
**Extends:** AD-031-R6 (one block by reference). One new ruling, AD-031-R9. The ranking, `top_n` and the selection rule (R5, R8)
are unchanged.
**Code:** `seldon/core/recall.py` (`listed_repositories`, `repositories`, `_touch_hits`); `seldon.yaml` `recall.repositories`.
**Tests:** `tests/test_recall_searches_every_listed_repository.py`.
**Evidence:** `docs/evidence/recall_repositories/replay.md`.

## 1. What was wrong

On 2026-12-26 a loop that compares estimates with actuals was filed in icsp_notebook and squiddy. It already stood in factory. The
search a task gets read only the repositories in the project's own `decisions.repositories`. No project named factory there, and most
name nobody.

## 2. Why not `decisions.repositories`

That map does three other jobs. It says whose registers are read together (`seldon/core/decisions.py` `settings`), whose
running pass holds this project's (`seldon/core/stations.py` `environment_repositories`), and where `<project>:<ref>` is
(`seldon/core/cross_project.py` `project_root`). A longer list there would make projects wait on each other.

## 3. Prior art

### External

- **Collection selection in federated search** (Callan 2000, "Distributed information retrieval"): choose which collections to
  search, because each one costs time and brings noise. Named, not fetched. *Followed* in choosing three of twelve from measured
  seconds and measured noise; *not followed* in choosing per query, since the three together cost about 20 s.
- The graphs search returned nothing on point; its rows are named for the query and were not relied on.

- saved receipt: db39e9047a6de8cf
- saved receipt: f005429aeadd7558

### Internal

- `recall.audit.repositories_from` and `prior_art.internal_roots_from` read every registered repository from factory's one portfolio
  list. *Not followed here:* the replay shows that all twelve push out more of a project's own hits for little gain. The three are a
  choice, not a second copy of that list.
- AD-031-R6: a project takes the block by reference. *Followed:* the list comes with it.

- saved receipt: 7fdeffad4c16ad9d
- saved receipt: 6ca2ce0bcc525cfa
- saved receipt: de0e312f920d0e15

## 4. The ruling

- **AD-031-R9. The search reads this repository, then its `decisions.repositories`, then each repository the resolved `recall:` block lists under `repositories` (`{name: path}`, relative to the searching project's primary checkout). A project that takes the block by `ref:` inherits the list, and a `repositories:` of its own replaces it. A listed repository that is not on the machine is a note; one already read, by name or by place, is not read again.**
  seldon.yaml lists factory, seldon and squiddy.

## 5. What follows from it

- **A project's own records keep their places.** A code that several repositories use (`REVIEW-005`) means this project's own first.
  A repository that only the shared list names adds candidates and never counts as a task that changed this project's files.
- **A small project's search goes from about 3 to about 20 s of CPU.** seldon, squiddy, arnold and hazbrief-mcp already paid that.
- squiddy, arnold and ai-readiness-kg hold a copy of the block, so nothing changes there until they add the list.
- slosh-pipe has no `recall:` block and gets no search.

## 6. What to watch

`Recall used:` lines that name another repository's record. In the 15 days before: 9 of 1,004
(`docs/evidence/recall_repositories/watch_before.md`), and 0 in icsp_notebook, critical-thinking-ai and factory. If those three are
still at 0 after two weeks, the longer lists cost reading and bring nothing, and the list should be cut.
