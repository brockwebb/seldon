# AD-037 ADDENDUM 10: R9's demand condition is withdrawn, an opt-in record states its measured baseline and starts at two, and the disk preflight reserves what running sessions may still write

**Date:** 2026-11-30. **Status:** Accepted. Implemented by SEL-075
(`cc_tasks/2026-11-30_SEL-075_ad037_r9s_demand_condition_is_ruled_on_against_the_operators_words_and_what_was_measured.md`).
It answers factory's filing `195f99d3`
(`cc_tasks/2026-11-30_filing_from_factory_ad037_r9s_demand_condition_cannot_be_met_where_queues_are_refilled_daily.md`).
**Amends:** AD-037-R9. **Reads, does not amend:** AD-034 §6, R7, R26, R38, R39; AD-038-R41, R49.
**Code:** `seldon/core/dispatch.py` (`disk_reserved`, `disk_state`'s `reserved_bytes`, `evaluate`);
`seldon/commands/dispatch.py` (`evaluate_queue`, `parallel_hold`); `seldon/commands/dispatch_worktree.py`
(`disk_recheck`); `seldon/core/qc.py` (`parallel_baseline`, `baseline_words`, `PARALLEL_BASELINE_DAYS`,
`PARALLEL_FIRST_MAX`). **Tests:** `tests/test_sel075_parallel_ruling.py`.

## 1. Evidence: R9's four reasons, read today

R9 (2026-10-11) held parallel dispatch at one until R6's stations and the disk preflight were live, and after that let a
project opt in "only on measured demand: on 3 of 7 days, two or more gate-clean tasks with disjoint Touches waited over
24 hours. No measured basis." It gave four reasons.

1. **The budget: does not hold as a reason to stay serial.** R9 said the weekly model budget, not wall-clock, binds,
   and parallel sessions spend it faster. Spend is now held by a mechanical grant per project per allowance week: on
   2026-11-30 factory's cost manager read seldon's `seldon_sessions` grant as 13,000,000 tokens, 9,480,331 spent, for
   the week ending 2026-12-05 02:00 UTC (`scripts/cost_manager.py status --project seldon --unit seldon_sessions`),
   and every factory-filed task carries a launch premise that refuses once the grant is spent. Parallel sessions draw
   on the same grant: they reach the cap sooner, never past it. The operator decided that the week's allowance is to be
   used in full (factory F-045 as amended by FAC-84, DN-009-D1 and D2; quoted in the filing). So the constraint R9 led
   with is a cap the machine enforces, and the binding constraint this week is wall-clock.
2. **The disk: holds in part.** c12 (`seldon.core.dispatch.disk_state`, SQ-010 ADDENDUM 02 D3.4) admits a launch when
   the free space on the worktree directory's volume (statvfs) is at least the configured branch's tree, measured from
   git, times `dispatch.disk_need_factor` (2). Worktrees already on the volume count only as the space they already
   occupy; nothing names them. A parallel pass measured c12 again between its own launches, but a session admitted
   earlier may still write up to its allowance, and nothing reserved that: two sessions could be admitted against the
   same free space. Under serial dispatch that cannot happen; under parallel dispatch it can. Measured on 2026-11-30
   (`du`-style block count of each `.claude/worktrees/*`, SEL-075 RESULT): the volume had 37.8 GB free; seldon held 16
   worktree directories (1.18 GB), factory 21 (1.46 GB), squiddy 7 (10.33 GB, median 1.20 GB), hazbrief-mcp 3 (8.43 GB,
   median 2.81 GB), critical-thinking-ai 13 (2.14 GB). Factory DN-010 item 1 found the constraint of 2026-11-29 was disk:
   58 finished worktrees held 35.79 GB that nothing used; HB-253 and SQ-163 remove finished worktrees. The gap this
   addendum closes is the dispatcher's own (R9 below); clearing finished worktrees is each project's.
3. **Touches and semantic conflicts: holds, and governs how far, not whether.** AD-034 §6 still says both things it
   said. What has changed since 2026-10-11: the plan defers a candidate whose Touches meet a running task's
   (`plan_launches`, `overlap`); the merge re-gates when main changed a file the branch changed; a protected path is
   refused in every lane (AD-038-R49); a lane branch may change only its declared writes (AD-038-R41); the union check
   reads every append-only merge (AD-034-R7); a merge needs recorded gate evidence (AD-034-R26); and where a project
   declares slices its full suite runs on main on a schedule and a red run closes the merges that can change a test
   (AD-034-R38, R39). Still true: Touches outside a lane is audited (`undeclared_writes`), not refused, and a task whose
   files main did not touch is not re-gated even if main changed code it depends on. The published work says this is
   the failure that remains after isolation (§2), and that integration stays sequential and test-gated, which is how
   seldon merges.
4. **The blind time: closed.** `seldon.core.stations.stations_live()` read
   `{a, b, c, d, worktree: true, all: true}` on 2026-11-30 (SEL-068 made the worktree station live; SEL-072 shows the
   supervisor's inspection on record in `seldon dispatch status`).

**The demand condition itself.** It measured 0 of 173 factory tasks over 24 hours (FAC-93, in the filing). In seldon's
own store, of the 40 tasks first launched in the 7 days to 2026-12-01T00:50Z, 2 waited over 24 hours from creation;
the median wait was 3.4 hours and the 80th percentile 6.1. As `qc.parallel_baseline` reads each consumer's store
(SEL-075 RESULT, the table there): factory 268 launches, median 0.1 h, p80 3.1 h, none over 24; critical-thinking-ai
68, 4.7 h, 8.2 h, none; squiddy 35, 2.5 h, 5.3 h, one; hazbrief-mcp 28, 0.5 h, 6.4 h, one. Waiting is real and sits below the bar on most tasks; a 24-hour wait would mean a coordinator
stopped feeding the queue, so the bar measures the refill cadence rather than demand. R9 recorded that it had no
measured basis.

## 2. Prior art

### Internal

The operator's repositories. R9 itself is the only ruling on a parallel opt-in; ai-readiness-kg's
DN-013-R3 asked for worktree-per-task dispatch and R4 for a daily full gate on main, which AD-034 and its R38 became;
factory DN-010 item 1 measured the disk; squiddy DN-035 ADDENDUM 01 gives a node its own disk floor from a measured need.

- internal receipt: query "max_parallel opt-in measured demand" | repo seldon@d46dde0028333083f451134a4ab9a519a85b1cd0 | hits docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md:249, docs/decisions/register/00259_seldon-ad-037-r9_accept.yaml:1, docs/decisions/register/00271_seldon-ad-037-r9_amend.yaml:1, docs/decisions/REGISTER.md:9
- internal receipt: query "max_parallel opt-in measured demand" | repo factory@4d24bd1f70979c1e7c1d1babeab17acc531d7daa | hits none
- internal receipt: query "parallel dispatch" | repo ai-readiness-kg@f3ef4a311c8b10d6c4f7c28ced718302ae2cf6c1 | hits docs/design/2026-10-06_DN-013_parallelism_known_endpoints_and_prose.md:19, docs/design/2026-10-06_DN-013_parallelism_known_endpoints_and_prose.md:37, docs/design/2026-10-06_DN-013_parallelism_known_endpoints_and_prose.md:45, handoffs/2026-10-07_desktop_audit_closure_dn013_parallel_known_endpoints_prose.md:15, handoffs/2026-10-07_dn013_tasks_registered_dcat004_v2_running.md:15, handoffs/2026-10-09_dcat_brief_shipped_budget_hold.md:15, handoffs/2026-10-07_dn013_tasks_registered_dcat004_v2_running.md:42
- internal receipt: query "disk floor" | repo factory@4d24bd1f70979c1e7c1d1babeab17acc531d7daa | hits docs/architecture.md:87, docs/design/2026-11-30_DN-010_what_fct10_settled_a_missing_piece_is_work_he_is_one_node_stops_by_stakes_and_the_disk.md:9, docs/2026-11-29_burn_plan_to_tuesday_noon.md:26, handoffs/2026-11-29_FCT-9_after_action_read_against_held_work_spend_is_the_coordinators_root_cause_first_five_queues_in_parallel_burn_to_tuesday_noon.md:19, docs/decisions/REGISTER.md:9
- internal receipt: query "worktrees disk free space reserve running sessions" | repo seldon@d46dde0028333083f451134a4ab9a519a85b1cd0 | hits docs/decisions/REGISTER.md:9
- internal receipt: query "Touches semantic conflicts parallel merge" | repo seldon@d46dde0028333083f451134a4ab9a519a85b1cd0 | hits docs/decisions/REGISTER.md:9

### External

The library arm. Factory-kg holds CAID (Geng and Neubig, arXiv 2603.21489 v2) and CooperBench (Khatua et al., arXiv
2601.13295 v2), read by factory FAC-98. Each passage below was matched against the held PDF's text
(`factory/corpus/inbox/caid2026.pdf`, `khatua2026cooperbench.pdf`; whitespace and hyphenation normalised) by this task.

- CAID: "The optimal degree of parallelism depends on two factors: the intrinsic parallel structure of the task and the
  delegation capacity of the central manager." Neither is measured here, which is why the first step is the smallest
  one (R9 below: two).
- CAID: "integration remains sequential and test-gated, limiting end-to-end acceleration", and multi-agent runs
  showed "wall-clock runtime is not substantially reduced despite parallel execution". Seldon's merge round is
  sequential and gated already; a project's gain from two is bounded by its merge queue, so the baseline records it.
- CooperBench: "A merge can be conflict-free yet still embed incompatible assumptions", and what is missing is
  "checkable commitments". Success fell as agents were added ("performance drops from 68.6% with 2 agents to 46.5% with
  3 agents"). This is R9's third reason in its published form; it is why the watch after opting in is the merge-blocked
  share, and why the first opt-in is two.

- library receipt: query "isolated agents merge incompatible assumptions" | graph factory/factory-kg | release factory_kg_graph_20261129_fac112b_2026-11-30.json sha256:960a0054f564a9ff1c32800adaa9eb095014514cf293c748e11a869dfdbc148f | rows khatua2026cooperbench#b99:35473-35791, khatua2026cooperbench#b98:34996-35471, khatua2026cooperbench#b94:33087-33614, caid2026#b37:18090-18701, caid2026#b109:37417-38690, caid2026#b5:233-2078
- library receipt: query "optimal degree of parallelism integration remains sequential" | graph factory/factory-kg | release factory_kg_graph_20261129_fac112b_2026-11-30.json sha256:960a0054f564a9ff1c32800adaa9eb095014514cf293c748e11a869dfdbc148f | rows caid2026#b98:31416-31452, caid2026#b113:40498-41534, caid2026#b93:27818-29725
- library receipt: query "scheduler reserves resource requests of running jobs before admitting another" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows doc_nasa_swe_072_1#b233:33336-33495, doc_nasa_swe_072_1#b321:51398-51565, doc_nasa_swe_072_1#b394:63902-64323, doc_rfc8493_1#b239:39379-39461, liang2026skillnet#b196:85617-86184

  None of these rows is on point (NASA SWE, RFC 8493 and an agent-skills paper; no scheduler text); nor were the
  `library` graph's rows for the same query (arXiv lesson notes on language-model training and agents).

**Not held, cited from memory and unverified** (this task's Network line is `none`): the Kubernetes scheduler places a
pod against a node's allocatable resources less the requests of the pods already bound to it, not against their
current use. The disk reservation below is that rule with c12's `need_bytes` as the request.

## 3. Rulings

- **Amends AD-037-R9: In every project the dispatcher shall keep parallel dispatch at `max_parallel: 1` until R6 (a) to (d), the worktree station and the dispatcher's disk preflight are live, and a project shall run above 1 only while an accepted record anchored at AD-037-R9 names it; that record states the project's baseline as `seldon dispatch status` prints it (over the 7 days before it: the tasks first launched, the median and 80th-percentile hours from a task's creation to its first launch, and the merged and merge-blocked finishes) and sets `max_parallel: 2` for a first opt-in; after 7 days at 2 the project records the same reading, and if its merge-blocked share of finishes is above the baseline's it returns to 1 and files to seldon; under `max_parallel` above 1 the disk preflight admits a launch only when free space less the allowances of the launches still running covers its need. The demand condition of 2026-10-11 (on 3 of 7 days, two or more gate-clean tasks with disjoint Touches waited over 24 hours) is withdrawn: it had no measured basis, it measured 0 of 173 where queues are refilled daily, and the budget it guarded is now a mechanical grant per project. Whether ai-readiness-kg opts in is its own record to write.**

Why each part:

- **No demand threshold.** The condition guarded the budget (reason 1), which a grant now guards; the remaining risks
  (disk, integration) are guarded by mechanisms that act per launch and per merge, not by a demand count. A new
  threshold would be a second unmeasured number.
- **A baseline on the record.** The project states what it measured before, so its first week at two is compared with
  something measured, not with an impression. The figures are the ones `seldon dispatch status` prints
  (`qc.parallel_baseline`), so a project measures nothing by hand.
- **Two first.** CAID: the degree depends on the work's parallel structure and the manager's capacity, neither measured
  here. CooperBench: success fell from two agents to three. Two is the smallest step that measures anything.
- **The return rule** compares a share with a share. It has no measured basis beyond "not worse than before"; a
  project that reads its own week otherwise writes a record saying why.
- **The disk reservation** closes the one gap in reason 2 that parallel dispatch opens. Each running allowance is
  reserved whole, which over-reserves by what the running sessions have already written; that errs toward a launch
  waiting for a later pass.

## 4. What this does not change

- **Touches stays declarative outside a lane, and a task main did not touch is not re-gated** (AD-034 §6). A project
  that opts in watches its merge blocks and `undeclared_writes` instead; this addendum adds no enforcement.
- **The in-run disk station** (`disk_in_run`, AD-034-R28) still reads the volume's loss since launch as the run's own
  use. Under parallel dispatch another session's writes count against it too; it stops a run only below its need and
  over its allowance, as before.
- **The serial pass is unchanged.** c12 has no `reserved_bytes` key at `max_parallel: 1`, and the recorded serial
  transcript holds.
- **No project's `max_parallel` and no opt-in record** is written here. Each project writes its own.
