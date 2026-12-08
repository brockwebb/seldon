# AD-036 ADDENDUM 27: what a session learns reaches the next at the point of use, and a lesson that stops being true is retired

**Date:** 2026-12-08. **Status:** Accepted.

**Decided by:** SEL-185
(`cc_tasks/2026-12-07_SEL-185_what_a_session_learns_reaches_the_next_session_at_the_point_of_use_by_a_few_thin_hooks_and_a_lesson_that_stops_being_true_is_retired_decided_on_record.md`
and its ADDENDA 01 to 03). It rests on the operator's words of 2026-12-07, quoted in the task:

- 21:40 EST: "start leveraging the actual knowledge and lessons that we're learning instead of forgetting them";
- 21:46 EST: "the functions and things are visible ... an actual component";
- 21:54 EST: "memory is not a storage system. Memory is a way of context engineering and retrieval and preventing drift".

**Relation to other rulings:**

- **New:** AD-036-R52 to AD-036-R57.
- **Extends, does not reverse:** R48 to R51 (ADDENDUM 26). R51 stands: no second store, and no claude-mem.
- **Reads:** AD-041-R1 to R5 (rules, ports, a thin shell; a test at its claim's layer), RECALL-001 Part C (the operator
  catch, a register record that binds nothing), and AD-038-R16 (the OODA knowledge source).

**Built by:** none yet. The plan is `cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md`.
This addendum changes no code, installs no hook and adds no configuration key.

**Evidence:** `docs/evidence/sel185/`: `sources_read.md`, `mapping.md`, `demand.md`, `demand.json`,
`lesson_sample.txt`, `guard_by_repo.txt`, `prior_art_searches.txt`, `tools/`.

## 1. What this is, by function

It stores nothing new. The stores exist: the event store, the decision register, RESULT files, the graph, and
factory's state. What is decided here is **how the right part of that record gets into a session's context at the
moment it applies, and how a session is kept from drifting from what the record holds**. This means:

- a few moments, keyed exactly;
- a lesson in an addressable form inside the existing register;
- retirement by the register's own events;
- every push recorded.

Every row of `mapping.md` was checked against this frame, and **none adds a store**.

## 2. Why

- **The record is not reaching sessions where it would apply.** Over 14 days (2026-11-24 to 2026-12-07), 1,177
  dispatched sessions made 5,459 failed tool calls. **4,802 (88%) repeat an error seen in an earlier session of
  another task.**
  - One error dominates: Claude Code's own worktree isolation refusing a command it cannot verify. That is 3,998
    calls, in 1,086 sessions (92%), and **77% of sessions that hit it once hit it again** (`demand.md`). seldon's
    session guard accounts for 27 more.
  - Every main repository's Claude Code memory index already names that trap at session start. The refusal's own text
    already says "split it". Neither push carries the specific workaround, and neither changed the rate
    (`guard_by_repo.txt`).
- **Lessons about files exist but are prose.** 15% of sessions edited a file that a prior RESULT's lesson section names.
  About 5 of 12 sampled pairs bear on the edit (`lesson_sample.txt`). None of those lessons has an id, a key or a status.
  Nothing fires when the file is edited.
- **Failure classes repeat.** Session-attributable failure classes repeated 10.1 times per 100 launches
  (`check_unrunnable`, `stop_gate_unpassed`, `session_failed`, uncommitted or out-of-lane writes, `return_unfiled`).
- **The coordinator's misses (SEL-178R, Step 4):** 3 class A items (4 questions) in 13 handoffs, and class A and B at
  2.2 per coordinator-day.
- **Stop condition 1 is not met.** The decision covers dispatched sessions and the coordinator.

## 3. Prior art

### External

All held, read at the source. Details are in `docs/evidence/sel185/sources_read.md`.

- **relate-coding-memory** (`github.com/tomasonjo/relate-coding-memory`, commit `16302aa3`, Apache-2.0), with the
  operator's copy of its article.
  - **Mechanism.** Hooks push at four moments (session start, before a file, before a command, after a failure). Each
    push is one **exact-key** lookup: a normalized path, a command's names, or a recorded error text found inside the
    failure message. Each is served by a resident worker in 8.6 to 37 ms. Each item is pushed once per session.
  - **Knowledge, not episodes.** Six kinds, each with a reason and the files it applies to.
  - **Judge.** A model judges a new item against up to 8 existing ones: `same`, `supersedes`, `refines`, `contradicts`
    or `unrelated`. Nothing is deleted.
  - **Staleness.** An item whose quoted lines are gone is shown "Not in the code now", not hidden.
  - **Failures.** Hook failures are swallowed silently.
  - **Evidence.** It solved 40 of 97 tasks against 31 with no plugin, best of two runs against one. By the author:
    "Please don't read too much into the exact numbers".
  - **Adopted:** exact keys, the moments the count supports, once per session, push-and-mark for staleness, nothing
    deleted.
  - **Departed from:**
    - the resident worker, replaced by a per-launch index;
    - silent failure (`~/GitHub/CLAUDE.md` section 4);
    - the model judge and the model extraction (no evidence isolates them, and the RESULT is already written);
    - the second store;
    - the user-confirmed retract (section 4 below).
- **Claude Code hooks reference** (held, `claude_code_hooks_reference.md`).
  - `additionalContext` is capped at 10,000 characters. It should be written "as factual statements rather than
    imperative system instructions", or it can trip prompt-injection defences.
  - `PostToolUseFailure` "doesn't fire" for permission denials: those fire `PermissionDenied`.
  - `mcp_tool` hooks are skipped at launch `SessionStart`.
  - A timed-out `PreToolUse` hook does not block.
  - Hooks also run inside subagents.
- **Agent Plugins** 1.0 (held index): it has no portable hook. The 1.1 draft the article cites is not held. Nothing here
  rests on it.
- **Lessons-learned systems fail when a person must go and look.** The NASA OIG audit of NASA's lessons-learned process
  (IG-12-012) found "lessons learned reporting is a low priority, time-consuming process". It also found that 6 of 10
  Centers "did not cross-reference lessons learned to their management or engineering standards, thereby further
  limiting the effectiveness of lessons learned". So a lesson belongs **in** the governing record (the register), keyed
  to what it governs, not in a separate system. Weber, Aha and Becerra-Fernandez 2001 (already adopted by RECALL-001):
  a repository a user must remember to query is rarely queried.
  - library receipt: query "lessons learned active delivery decision point" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows nasa_oig_ig_12_012#b136:42224-42292, nasa_oig_ig_12_012#b27:8670-9706
- **Insights drawn from an agent's own past runs** and put into its context for a new task, with no parameter update:
  ExpeL (Zhao et al.). The agent "extracts insights" from its experience pool and attempts unseen tasks "augmented with
  extracted insights".
  - library receipt: query "lessons learned active delivery decision point" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows zhao2024expel#b30:11754-12767
- **Stale shared facts.** "without coordination, agents overwrite each other, read stale information, or rely on
  inconsistent versions of shared facts" (Yu et al.). Stale facts are found from the queries they fail to answer
  (Ilyas et al., "Growing and serving large open-domain knowledge graphs"). This is the reason for a status on every
  lesson and for the staleness check at push time.
  - library receipt: query "knowledge supersede retire stale" | graph seldon-biblio | release seldon_biblio_graph_20261111_sel037_2026-11-11.json sha256:076422bb8382009ff8c0105c7ae07dd9b2f2a86b7ff7fd24b4674e219c6b7b4c | rows yu2026multiagentmemory#b36:4119-4569, ilyas2023growing#b58:19385-19931

The record tier (R48) is built but off: `seldon.yaml` has no `prior_art.internal.record_include` (ADDENDUM 03
item 1). So the internal receipts below searched the design tier only. A RESULT or after-action report missing from
them is not evidence that the record lacks it.

### Internal

- **Active delivery is adopted already**, at filing and at a coordinator's start (RECALL-001, R49). This addendum
  carries it to the moments inside a session.
  - internal receipt: query "lessons learned active delivery decision point" | repo seldon@f2411c88208b580f1d3f823ed182ba32ba364f2e | hits docs/design/AD-036_ADDENDUM_26_the_record_reaches_a_coordinator_at_its_start_and_at_the_turn_of_need_and_the_search_reaches_results_as_a_tier_of_its_own.md:71
- **A session-start hook is already injecting text into every session.** The superpowers plugin's `SessionStart` adds
  3,321 characters per session (squiddy H-005). A start push has a measured cost, and it is paid today by text that is
  not the project's record.
  - internal receipt: query "hook additionalContext session start" | repo squiddy@6f5d8185bf83e3ebd17f75a3727c7e64b0d5abde | hits docs/H-005_delivery_report.md:75
- **The register already retires by event and keeps history.** The OODA knowledge source already pushes record facts
  into a successor task before it launches (AD-038-R16). This task's ADDENDUM 03 is one.
  - internal receipt: query "knowledge supersede retire stale" | repo seldon@f2411c88208b580f1d3f823ed182ba32ba364f2e | hits docs/design/AD-038_ADDENDUM_07_the_ooda_as_a_knowledge_source.md:37, docs/decisions/REGISTER.md:9
- **The operator's need** that a failure be preceded by "a look at whether the failure's class has been seen before"
  (factory FAC-StRS-104).
  - internal receipt: query "just in time retrieval point of use" | repo factory@173a619a0871365cd664a0cda1053bdae3037434 | hits docs/se/strs.md:204, docs/se/strs.md:84
- **What recall already measured** (`seldon/core/recall.py`, stage 0, SEL-061). A RESULT handed only because its task
  changed a file this task names was opened 5.0% of the time (n 398). A cited RESULT was opened 17.8% of the time
  (n 3,810). So a file-moment push carries the lesson's text, not a pointer to a RESULT.

## 4. Decisions

- **AD-036-R52. Inside a dispatched session the record is pushed at three moments and no others: its launch, in the launch prompt the dispatcher already writes; before an edit to a file (`PreToolUse` on `Edit|Write|MultiEdit|NotebookEdit`); and after a call fails or is denied (`PostToolUseFailure` and `PermissionDenied`); nothing is pushed before a shell command or a read; a coordinator run in Claude Code gets R49 at its start by a `SessionStart` command hook and R50 when it asks, and a Desktop thread gets R49 and R50 once their MCP forms exist.**
  Why:
  - 88% of failed calls are re-hits of a known error. About 6 to 7% of sessions edit a file a bearing lesson names.
  - A shell command's failures here are about its shape, not its name, so the article's name-keyed lookup before a
    command would not catch them. Reads were not counted.
  - In a dispatched session the launch prompt is already the start moment, written and recorded by the dispatcher, so
    no `SessionStart` hook is added there.
  - `PermissionDenied` is included because the hooks reference says a denial does not fire `PostToolUseFailure`. Which
    event each kind of refusal fires is measured before the trigger is built (plan item 2).
- **AD-036-R53. Each hook is a trigger that holds no rule: a standard-library reader, shipped in seldon and placed by the dispatcher's per-launch settings (never a repository's `.claude/settings.json` and never `~/.claude`), looks up an exact key in a per-launch index that seldon's recall module builds when it writes the launch prompt, and returns at most `recall.top_n` lines as `additionalContext`, written as facts, each lesson at most once per session, with no model call and without importing seldon; every choice of what is pushed is a rule in the recall module, tested there (AD-041-R5).**
  Why:
  - A fresh `python -P -m seldon` costs 0.81 s just to start. `seldon recall` costs 19.4 s, and the record tier loads
    in about 20 s. A standard-library reader of a 2,000-key index takes 0.02 s.
  - The article gets its speed from a resident worker. A per-launch index gets the same lookup cost with nothing
    resident.
  - The keys: for an edit, the edited file's repository-relative path. For a failure, every recorded error text of at
    least a configured length found inside the failure's text, as the source does. A payload is never a free-text
    query (ADDENDUM 03 item 5).
  - The dispatcher's `_session_settings` already places the stop gate and the tool gate on the launch line. That is
    where a hook goes, and the March 2026 pile-up in `~/.claude` is why it goes nowhere else.
- **AD-036-R54. A lesson is an accepted register record of `kind: lesson`, as an operator catch is a record of `kind: catch`: it binds no task, recall lists and pushes it, and it carries its statement, its reason, its `applies_to` keys (repository paths, command names, error texts), and its source with the lines it rests on quoted and hashed as a decision's source is; it is retired only by the register's own `supersede` or `deprecate`, with its reason, after which it is no longer pushed and stays in the record.**
  Why:
  - NASA's audit found lessons not cross-referenced to the governing standards lose their effect. The register is
    seldon's governing record.
  - RECALL-001 Part C already put an observation that binds nothing into it.
  - Nothing is deleted (AD-033).
  - **The user-confirmed retract is not adopted.** A retirement is reversible and recorded. Under `~/GitHub/CLAUDE.md`
    section 2 it does not wait on the operator, who may override it.
  - The register has no `contradicts` event. Two active lessons on one key are both pushed, and their count is a
    reading.
- **AD-036-R55. The capture is the RESULT, with no second model call: a RESULT may carry a `## Lessons` section whose lines follow one grammar (the statement; `applies to` its keys; `because` its reason; `quote` a path and its lines; optionally `supersedes` or `refines` a lesson id), and the dispatcher's merge files each line as a lesson record by code; a line whose key matches an active lesson and names neither is filed and reported as a same-key pair, never refused; no session-start line asking for reasons is added.**
  Why:
  - Every dispatched session already writes a RESULT with its departures and reasons.
  - The article's extraction and judge calls exist to produce what a RESULT already holds.
  - The held evidence does not isolate the effect of either call or of the start line. The benchmark measures the
    whole plugin against none, best of two runs against one.
  - Stop condition 3 forbids a stop, hence "never refused".
- **AD-036-R56. A lesson that quotes lines is checked at push time against the file in the session's tree; if the quoted lines are gone it is pushed set apart and marked as not in the code now, never silently dropped; a lesson keyed on a command or an error is not checked by running.**
  Why: the source shows a stale item and explains it as "how the code was ... a starting point, not a verdict". Hiding
  it loses the history a re-hit needs. A command check by running costs a run per push, and no count here asks for it.
- **AD-036-R57. Every push is recorded: the reader appends one line per push (moment, key, lesson ids, session) and one per failure to read the index, to a per-launch file beside the session's log; the dispatcher folds that file at the session's finish into one audit-only `recall_pushed` event in the event store, as `recall_listed` is; R49 and R50 keep their committed lines in `state/prior_art_queries.jsonl`; a trigger that pushes without recording, or fails without recording, is not built.**
  Why:
  - ADDENDUM 01 item 5 and ADDENDUM 03 item 3 require it.
  - The committed query log takes one commit per line (AD-036-R11). That fits a run of R49 or R50. It does not fit a
    push inside a session's worktree, where a commit per edit or failure would dirty the tree and contend for the index
    lock.
  - The event store's audit-only form is the held pattern for recall's records. The source swallows hook failures;
    seldon records them.

## 5. Its functions and its readings (the text factory's pages show)

### Functions

Each function gets one line: what triggers it, what it reads, what it returns, and the command that runs it by hand.

| Function | Trigger | Reads | Returns | By hand |
|---|---|---|---|---|
| Recall at filing (RECALL-001) | `seldon cc register` | RESULTs, Issues, decisions, kept branches, by what the task cites and touches | ≤ `top_n` lines, in the launch prompt | `seldon cc register` (prints it) |
| Launch push (R52) | the dispatcher writes the launch prompt | the above, plus active lessons for the task's touched files and the repository's session-scoped lessons | ≤ `top_n` lines in the prompt, and the per-launch index | *to build:* `seldon recall --launch <task>` |
| Edit push (R52, R53) | `PreToolUse` on an edit tool | the per-launch index, by path | ≤ `top_n` lesson lines, stale ones marked | *to build:* `seldon recall --file <path>` |
| Failure push (R52, R53) | `PostToolUseFailure` or `PermissionDenied` | the per-launch index, by recorded error text | ≤ `top_n` lesson lines with their workaround | *to build:* `seldon recall --error "<text>"` |
| Coordinator start (R49) | opening a thread | the handoff, RECALL-001, the record tier | ≤ `top_n` lines | `seldon go --brief <handoff>` |
| Turn of need (R50) | the coordinator asks | the record tier, RECALL-001 | ≤ `top_n` lines | `seldon recall --query "<a few words>"` |
| Lesson capture (R54, R55) | the merge of a task whose RESULT has `## Lessons` | the RESULT | one `kind: lesson` record per line | *to build:* `seldon decision lesson …` |
| Retirement (R54) | a later lesson or a person | the register | `superseded` or `deprecated`, with a reason | `seldon decision supersede`, `seldon decision deprecate` |
| Push record (R57) | every push and every failure to read | the per-launch file | one `recall_pushed` event per session | *to build:* `seldon recall --pushed <task>` |

### Readings

These are sensors only. They are reported where the gate's record is read (`seldon go`) and on factory's pages. None
of them stops, alerts or checks in.

- **Lessons held, retired and marked stale:** from the register, by status, and from `recall_pushed` stale flags.
- **Pushes per session, by moment:** from `recall_pushed`.
- **Pushes followed by use:** a pushed lesson id named in the RESULT's `Recall used:` line, or the session opening the
  lesson's source after the push (RECALL-001's measure, from the session log).
- **Questions put to the operator whose answer was on record:** from `item3_went_wrong_lists.py` (SEL-178R).
- **Re-hits of a known error in a session after a push of its lesson:** from the session log and `recall_pushed`.
- **Repeats of a session-attributable failure class per 100 launches:** from factory `state/failure_classes.json`
  and `docs/evidence/sel185/tools/demand.py`.

## 6. Hypotheses, with bounds and what refutes them

- **H1, the failure moment.**
  - *Baseline:* 77% of sessions refused once by the worktree isolation were refused again (837 of 1,086, 2026-11-24
    to 2026-12-07).
  - *Prediction:* among sessions that receive a failure push carrying the recorded workaround, at most 50% hit the
    same signature again after the push.
  - *Refuted* if 70% or more do, over the first 100 such sessions.
  - If the worktree refusals are answered at their cause first, H1 is measured on the next most frequent re-hit
    signatures instead, against their own baseline from `demand.json`.
- **H2, the launch push.**
  - *Baseline:* 10.1 session-attributable class repeats per 100 launches.
  - *Prediction:* at most 7.0 per 100 over the 14 days after those classes' lessons are pushed at launch.
  - *Refuted* if 9.5 or more.
  - A class whose cause is fixed in the window is read apart, because a fix, not a push, would explain its drop.
- **H3, the coordinator.**
  - Conditional on factory running the coordinator in Claude Code with R49 at start.
  - *Baseline:* class A and B at 2.2 per coordinator-day.
  - *Prediction:* at most 1.0 over 10 coordinator-days.
  - *Refuted* if 2.0 or more.
- **H4, the edit moment.** There is no baseline, because nothing is pushed there today. *Withdrawn by a new addendum*
  if fewer than 5% of the first 200 edit pushes are followed by use. 5% is SEL-061's file-history open rate, the
  weakest reason recall has measured.

## 7. What is not decided, and whose it is

- **Its name, and whether it is a component or a layer: the operator's** (ADDENDUM 02 item 1). It is referred to here
  by what it does.
- **What else manages a session's context today** (ADDENDUM 02 item 3), so that the naming conversation starts from the
  whole:
  - the launch prompt the dispatcher writes, with RECALL-001's block ahead of CLAUDE.md;
  - the CLAUDE.md files (global, `~/GitHub`, project);
  - the task file and its addenda, including those the OODA knowledge source writes;
  - RECALL-001's recall at filing;
  - the handoff, and `seldon go` with R49's block;
  - R50 on demand;
  - Claude Code's own auto-memory index, per machine and outside seldon's record;
  - plugin hooks such as superpowers' `SessionStart` text;
  - the gates' refusal texts, which are pushes too.
  This addendum decides one piece of that.
- **Whether the worktree refusal is answered at its cause.** It recurs in 92% of sessions. The refusal is Claude Code's
  own worktree isolation, not seldon's code; what seldon owns is the launch (its prompt and its settings). Under
  `~/GitHub/CLAUDE.md` section 16 it is a recurring class to diagnose at its cause, not a recall question. It is given
  to the coordinator in SEL-185's RESULT.
- **Whether a model judge or a model extraction would earn its cost.** The held sources do not isolate either. The
  relate-coding-memory repository has a judge benchmark (`eval/judge-bench`) that was not held.
- **The configuration keys** (`recall.push.*`: the minimum error-text length, the moments switched on). The build
  task adds them. This one adds none.
- **The coordinator's move to Claude Code:** factory's (DN-024 section 3).
- **Whether the auto-memory notes become lessons:** the operator's, with the naming.
