# SEL-199 rulings on six waiting filings from factory (2026-12-09)

**Task:** SEL-199 (`ca3f1870`). **Read on:** main at `cebf56a3`. **Form:** SEL-152's
(`docs/evidence/filing_rulings_2026_12_05/rulings.md`).

**How each was searched.** Each id8 and each filing's stem was searched across `cc_tasks/` and `docs/`. No task file
names any of the six id8s. The id8s appear only in dispatch-status snapshots, the flow reading and one after-action
lead list. Three task files name a filing's stem or describe it in their text:
- SEL-153 names filing 4's stem;
- SEL-160 and SEL-161 cover filing 5 (below);
- SEL-179's RESULT quotes filing 3's numbers.

`git log` on main was read for each task found. Each filing's code or document was then read as it is on main.

**Limit.** The task allows at most two fix tasks, filing 1's first. The second went to filing 6. It carries the
operator's own ruling of 2026-12-05 ("Library is supposed to be the ONE thing. Anything else is merged into it or
renamed"), and factory's DN-021 step R6 waits on it. Filing 2's harm is a display gap: the pass decides correctly and
does not say why. It is ruled **fix, not yet filed**, and its design is below.

## Summary

| # | id8 | Ruling | Points to |
|---|---|---|---|
| 1 | `4f82a76a` | fix | SEL-200 (`1fdc95bb`) |
| 2 | `3131b993` | fix, not yet filed | open (design below) |
| 3 | `4da8d355` | fixed already (questions 1, 3, 4); question 2 declined | SEL-181 `dd9173cf`, SEL-186 `380b8f43`, AD-041 seams; closed |
| 4 | `6471562e` | fixed already | SEL-149 `535afb34`, SEL-153 `306407d5`; closed |
| 5 | `d5747148` | fix, filed already | SEL-161 (`b7498272`), held by the operator; open |
| 6 | `f8637fd8` | fix | SEL-201 (`f577432d`) |

## Filing 1 `4f82a76a`: decision.md line 66 quotes "finish before start" as Sugimori et al. 1977's words

**Read.**
- `docs/evidence/finished_work_first/decision.md` line 66 is as the filing says. It quotes "finish before start" as
  the paper's pull rule and says the paper was "not read for this decision".
- Factory's `docs/evidence/srpt_works/verdict.md` (FAC-286) read the held copy (`sugimori1977tps`, pp. 553-564). The
  phrase is not in it. The rule in the paper's words is on p. 555: "the following process withdrawing the parts from
  the preceding process".
- The verdict file also checks the three closed works against OpenAlex and Crossref. Every bibliographic detail holds.
  Their statements stay "not verified against a held copy", as the decision already says.
- The decision file is a receipt of register record 00529 (AD-034-R46 amend), which records its path and no hash, so
  a wording fix changes no record.
- AD-034 ADDENDUM 30 line 26 cites the paper without quotation marks and is not wrong.

**Ruling: fix.** Task: **SEL-200** (`1fdc95bb`), 0.1M.
- Line 66 names the rule in the paper's own words, with its page.
- Section 3.2 points at factory's verdict file for all four works, and carries factory's precision note on Schrage
  and Miller 1966.
- The edit is marked in place as an erratum.
- No ruling changes. The filing says the paper's rule supports the decision's direction.

## Filing 2 `3131b993`: a lane task waiting on a lane slot held by a running lane task gets no line in the pass

**Read.**
- `seldon/core/dispatch.py` `first_refusal_reason` (line 3474) still has no `c6` branch. A row whose `c6` is
  `lane.lane_c6(...)` with `reason: lane_slots` (`seldon/core/lane.py:102`) returns `None`, so `_refusal_lines`
  (`seldon/commands/dispatch.py:2451`) prints nothing for it.
- `seldon/commands/dispatch_worktree.py` lines 391 to 396 print `waits (...) on` only for rows in `ready` that have a
  `plan["deferred"]` entry. A row that failed c6 is not in `ready`.
- No commit since the filing changed either function's handling of c6. The filing's mechanism holds on main as it is
  now.

**Ruling: fix, not yet filed**, because of the two-task limit. The dispatcher decides correctly, and only the record is
silent. Its cost is a model check-in per aged `idle_slot:unnamed` episode in factory (OODA-322 was one).

**Design for the filing task.**
- `first_refusal_reason` gains a `c6` branch, placed after the system-wide reasons:
  - a lane row returns `lane_slots`;
  - a non-lane row whose c6 failed on an in-place claim returns its own reason (read `c6`'s fields for it). The filing
    did not check this case, but the code path has the same gap.
- `_refusal_lines` prints a failed-c6 lane row in the existing wait form, `  <id8> waits (lane_slots) on <holder
  id8s>  <source file>`, with the holders from `c6["lane_running"]`. Factory's age watch then reads it with its existing
  pattern and needs no change. `dispatch_last_pass.json` carries the same line.
- Tests: plant a lane project with `slots: 1` and one lane task running. Assert the second lane task's line names the
  holder, in the log and in the last-pass record. Plant the case where the holder is chosen in the same pass, and
  assert it still prints once, not twice.
- Touches: `seldon/core/dispatch.py`, `seldon/commands/dispatch.py`, a new test file, and the task's evidence
  directory. Expected Spend is 0.3M or less (the build class median is 196k and its 80th percentile 320k, at
  registration on 2026-12-09).

## Filing 3 `4da8d355`: seldon's one lane is about 90 % busy and a filing takes a median 31.6 hours to close

**Read.**
- AD-041 and the seam plan (`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`):
  six seams have landed, SEL-184, SEL-187 and SEL-192 to SEL-196, each with its before and after recorded.
- SEL-179's RESULT re-ran factory's FAC-296 instrument unchanged for 2026-11-30 to 2026-12-07. The lane was busy 88 %
  (161.24 h of 184.0 h). SEL-181 (`dd9173cf`, register record 00554 `SEL-181-OPT-IN`) then opted seldon into
  `max_parallel: 2` on 2026-12-08. The second slot is for tasks that change no code, such as this ruling task. The
  record's baseline is a wait median of 7.5 h and a p80 of 10.7 h. The same reading is due after seven days at two.
- SEL-189's RESULT read where each other repository's test time goes, so the same bottleneck is not built there.
- The gate: SEL-174R and SEL-182R defined a budgeted short run before merge, with the whole suite on main on a
  schedule. SEL-186 (`380b8f43`) switched it on at 1,000 unit-seconds, with a predicted median of 171 s against about
  34 minutes.
- `seldon dispatch status`, read live 2026-12-09: `max_parallel: 2`, opted in. Last 7 days: 113 launches, wait median
  7.5 h, p80 10.8 h. The window is still mostly before the opt-in.

**Ruling: fixed already** for questions 1, 3 and 4. **Question 2 is declined.** Closed with `seldon task close`.
1. *A fix for a defect that refuses consumer merges waits its turn.* `seldon task precede` already orders a named task
   ahead, and factory's coordinator uses it. Finished work waiting to land goes first (AD-034-R46 as amended,
   ADDENDUM 30). A ruling task no longer competes with code work, because it takes the second, read-only slot.
2. *A filing waits for a ruling task before it is work.* **Declined.** A filing is a report and never a candidate
   (AD-036-R6). The filer has read the code but cannot weigh it against seldon's open work and its decisions. The
   ruling step costs one read-only lane slot, which no longer delays a build. Factory may raise a filing for ruling
   sooner by its own age watch (`scripts/age_watch.yaml`), as the filing offers.
3. *What a code change costs at the gate as the suite grows.* Answered by the budgeted gate (SEL-186) and the seams
   (AD-041). A change runs its own tests and its selected tests up to the budget, and the rest run on main on a
   schedule.
4. *Whether a red that a second task meets is seldon's to class and clear by code.* Yes. SEL-163 (`c6a5772e`) is that
   task: a red on main's base, or in another task's gate within 24 hours, is recorded as main's red, and the kept
   branch is re-gated by code. It is held by the operator, and this task does not lift the hold. The budgeted gate's
   R39 and R58 (a red scheduled run closes merges that can change a test, and records which gate left the file out)
   cover the other side.

**What would reopen it:** SEL-181's seven-day reading (due about 2026-12-15) not below its baseline wait median of
7.5 h, or the median age at close of factory's filings in seldon not falling over the same window.

## Filing 4 `6471562e`: the cause of factory's dirty tree of 2026-12-05, as factory found it

**Read.**
- SEL-149 (`535afb34`, RESULT `3214eb07`) confirmed the cause from seldon's side, with one correction (the
  dispatcher's launch-record commit), and fixed the filing's side. A filing now commits its task file, or leaves
  nothing registered and nothing on disk, and a commit that meets a held index waits (`filing.git_index_waiting`).
- SEL-153 (`306407d5`, task `d1ad3ae7` completed) made the dispatcher's record commits wait for a held index the same
  way.
- The filing's own ADDENDUM 01 withdraws one clause and says: "Factory asks for nothing more here." Its one extra fact,
  the measured `git add` hold of a store in the tree, bears only on SEL-153's wait. Seldon's store is out of the tree
  (AD-040).

**Ruling: fixed already**, by SEL-149 and SEL-153. Closed with `seldon task close`.

**What would reopen it:** a registration with `source_commit: null` and its file left staged, made after `306407d5`
reached the consumer's seldon.

## Filing 5 `d5747148`: SEL-146 removed a parameter factory's merge-gate test passes

**Read.**
- `stations.parts_registration_refusal` has no `registration` parameter on main, as SEL-146 left it. Factory filed its
  own test's repair beside the filing.
- `/opt/anaconda3/bin/python -m pip show seldon` still gives `Editable project location: /Users/brock/GitHub/seldon`.
  Factory's `gate_command` is `/opt/anaconda3/bin/python -m pytest tests/ ...`. So a consumer's gate still imports
  seldon's moving main, not the pinned release (case H10).
- SEL-161 (`b7498272`, `cc_tasks/2026-12-06_SEL-161_a_seldon_release_reaches_the_other_repositories_at_stated_times_after_each_ones_own_gate_has_passed_on_it.md`)
  is the fix in the filing's second shape. A seldon merge cuts a candidate release, each registered consumer's own gate
  runs on it, and a consumer moves only when its gate passes. It tells its session to read this filing and to file
  the return if its result answers it.
- SEL-161 is held by the factory coordinator (Desktop thread FCT-17, 2026-12-06 13:10 EST). This task does not lift
  it.
- `cc_tasks/2026-12-06_SEL-160_...` is an earlier copy of the same task with an `**Answers:**` line naming this
  filing's stem. It is not in the graph as a task (SEL-161 is the registered one).

**Ruling: fix, filed already**, as SEL-161. It is not refiled here. The filing stays open until SEL-161's return closes
it.
- The first shape (read the consumers' code for a removed public name before merge) is **not adopted on its own**. It
  catches only a removed or renamed name. A consumer's gate run on the candidate catches every break the consumer's
  own tests can see, that one included.
- SEL-161 closes the filing only if a consumer's gate stops importing seldon's editable main. Its step 1 reads what
  each consumer imports. Its RESULT must say whether factory's `gate_command` now runs against the candidate or the
  promoted release, or the return does not answer this filing.

**For factory:** SEL-161 names this filing in prose, not by id8 or `**Answers:**`, so the age watch will keep holding
it. When the hold is lifted, an ADDENDUM to SEL-161 carrying `Answers: seldon:2026-12-05_filing_from_factory_sel_146_removed_a_parameter_factory_s_merge_gate_t`
would let the age watch read it as answered.

## Filing 6 `f8637fd8`: the operator wants one thing called library, and seldon's prior-art library arm carries that name

**Read.**
- Factory's `docs/evidence/fac293/other_libraries.md` row 5 proposes **renamed**, to what it searches: `--graphs`,
  `prior_art.graphs`, `graph receipt:`. The Library has no search index to merge the arm into.
- In seldon the name appears 126 times in `seldon/core/prior_art.py`. It also appears in the CLI flag
  (`seldon/commands/prior_art.py:196`), the registration look's "Library:" lines (`seldon/core/filing_look.py`,
  SEL-130), `go.py`, `mcp_server.py` and the receipt grammar of AD-036-R1, R2, R19, R21 and R26.
- A scan of `~/GitHub/*/seldon.yaml` on 2026-12-09 found that every consumer takes `prior_art` by `ref` to seldon's
  file. Only seldon declares `prior_art.library`.
- `library receipt:` lines are in 438 files under `docs/` and `cc_tasks/` across 11 checkouts: seldon 92, squiddy 90,
  factory 70, hazbrief-mcp 66, slosh-pipe and its three worktrees 103, ai-readiness-kg 9, critical-thinking-ai 7,
  census-web-concept-inventory 1.

**Ruling: fix.** Task: **SEL-201** (`f577432d`), 0.8M. Answers to the filing's questions:
1. *Will seldon rename the arm, and to what?* Yes. It takes factory's proposed names: `--graphs`, `prior_art.graphs`
   and `graph receipt:`. "Library:" in printed lines becomes "Graphs:". `--library` is refused with a line naming
   `--graphs`.
2. *How do the committed receipts keep verifying?* The verifier reads `library receipt:` and `graph receipt:` as one
   receipt kind for all time, and the writer writes only the new form. History is not rewritten. If the release a
   dispatcher runs requires the old key, the key in `seldon.yaml` is switched after promotion (SEL-201 step 4).
3. *Sequencing with squiddy's `library` graph rename.* Independent. Squiddy's rename changes only the path value
   under the renamed key. Neither waits on the other.

**For factory:** `scripts/fac75_library_search.py` is renamed after SEL-201 lands (factory DN-021 section 10, step R6).
