# RESULT: SEL-185, what a session learns reaches the next session at the point of use, and a lesson that stops being true is retired: decided on record

**What seldon already had.** Recall pushed the record at one moment only: into a task's launch prompt when it is
filed (RECALL-001). The OODA writes record facts into a successor task. R49 and R50 give a coordinator its start lines
and a query command, as CLI commands. The register retires a record by `supersede` and `deprecate` and keeps the
history.

**What was missing.** Nothing reached a session while it worked. 88% of the 5,459 failed calls in 1,177 sessions over
14 days repeat an error another task already hit. 92% of sessions were refused by Claude Code's worktree isolation,
and 77% of those were refused again, although every main repository's memory index names that trap. A lesson in a
RESULT had no id, no key and no status.

**What is now decided.** AD-036 ADDENDUM 27, R52 to R57:

- **Three moments.** The record is pushed into a dispatched session at three moments: the launch prompt, before an edit
  to a file, and after a failed or denied call. Nothing is pushed before a shell command.
- **Thin triggers.** Each trigger is a standard-library reader of a per-launch index, 0.02 s per event, and holds no
  rule.
- **The lesson.** A lesson is a `kind: lesson` register record, retired only by the register's own events. Its capture
  is the RESULT's `## Lessons` lines, with no model call.
- **Staleness and the record.** Stale lessons are pushed marked, not hidden. Every push is recorded.

**The first thing to build.** Plan item 1: a `kind: lesson` in the register, and the launch prompt carrying the active
session-scoped lessons, seeded with three from the record (the worktree shapes, a check runs without a shell, a RESULT
takes the full stem).

Recall used: seldon:2026-12-07_SEL-178R_a_coordinator_thread_starts_with_the_record_that_bears_on_its_handoff_and_the_search_reaches_results_and_after_action_reports, seldon:AD-041-R5, seldon:AD-038-R16

(How each changed the approach:

- **SEL-178R** supplied the coordinator baseline, the logging port that R57 extends, and the fact that the MCP forms
  were not built.
- **AD-041-R5** is why every choice is a rule in the recall module and every hook is a trigger holding none, and why
  each plan item's first test is a rule test.
- **AD-038-R16** is a push that already exists (mapping row 1). Its ADDENDUM 03 to this task is one.

The others were read for bearing:

- SEL-183's plan file gave the plan's form. Its RESULT was not needed.
- RECALL-001's code, not its RESULT, gave the `catch` precedent.
- SEL-180 came through ADDENDUM 26.
- MODEL-002 and arnold ADR-004 share words only.)

## Part A: hold, read, and map

### Step 1: the sources

Everything was held on disk and read: `docs/evidence/sel185/sources_read.md`.

| Source | Where held |
|---|---|
| relate-coding-memory at commit `16302aa3`, 26 files: the hooks, the adapter, recall, keys, anchors, the judge, the prompts and the eval READMEs | `~/kg-archive/inbox/agent_memory_2026-12-07/relate-coding-memory_16302aa3/` |
| Claude Code's hooks reference and hooks guide | the same inbox |
| The Agent Plugins index page | the same inbox |

**Corrections to the coordinator's reading:**

1. **A resident worker.** The lookups run in a resident worker reached over loopback HTTP (8.6 to 37 ms per query). They
   do not run in a fresh process per event.
2. **Exact keys.** The keys are a normalized path, a command's names, or a recorded error text found inside the failure
   message. A payload is never a free-text query. This answers ADDENDUM 03 item 5.
3. **Stale items are shown.** A stale item is shown under "Not in the code now". It is not hidden.
4. **`contradicts` keeps both.** It keeps both items current and marks the older one DISPUTED.
5. **Silent failures.** Hook failures are swallowed silently (`hook.ts`). seldon does not copy that.
6. **The evidence.** It is best-of-two runs against a single baseline, within run-to-run variation. The only other
   published eval measures a read gate, "Not memory quality".
7. **The hooks reference.**
   - `additionalContext` is capped at 10,000 characters and should be written as facts.
   - A permission denial fires `PermissionDenied`, not `PostToolUseFailure`.
   - `mcp_tool` hooks are skipped at launch `SessionStart`.
8. **Agent Plugins.** Version 1.0 has no portable hook. The 1.1 draft the article cites is not held, and nothing rests
   on it.

### Step 2: prior-art searches

The four queries were run on both arms, as `--internal` and `--library` (the CLI has no `--arm both`). The output is
`docs/evidence/sel185/prior_art_searches.txt`. The receipts are in ADDENDUM 27, section 3.

The record tier is off (ADDENDUM 03 item 1), and the note says so beside its receipts.

New external grounding came from the library:

- **The NASA OIG audit of NASA's lessons-learned process (IG-12-012).** It found reporting "a low priority,
  time-consuming process", and that 6 of 10 Centers "did not cross-reference lessons learned to their management or
  engineering standards". This is the reason a lesson goes into the register.
- **ExpeL.** An agent's own extracted insights are put into its context for a new task.
- **Yu et al. and Ilyas et al.** on stale shared facts.

### Step 3: the mapping

`docs/evidence/sel185/mapping.md` has 15 rows, one per mechanism, with what is held (file and line), what is missing,
and the gap type. **No row adds a store.**

**Held:**

- RECALL-001's launch block;
- R49 and R50, as CLI only;
- R48, built but off;
- the register's `supersede`, `deprecate` and the `catch` kind;
- decision records' quoted, hashed source;
- `staleness.py`;
- the dispatcher's per-launch hooks (`_session_settings`);
- factory's `lessons.yaml` dispositions and `failure_classes.json`.

**Not adopted:**

- the start line asking for reasons;
- the user-confirmed retract;
- the push before a shell command.

### Step 4: the demand

`docs/evidence/sel185/demand.md` comes from `tools/demand.py`. It is read-only, makes no model call and took 47 s. It
covers 1,177 sessions, 2026-11-24 to 2026-12-07.

| Moment | Count |
|---|---|
| Before an edit | 179 sessions (15%) edited a file that a prior RESULT's lesson section names. A hand sample (12 pairs, seed 185) put about 5 of 12 as bearing on the edit, so about 6 to 7% of sessions. |
| After a failure | 4,802 of 5,459 failed calls (88%) re-hit an error signature another task hit earlier. 3,998 are Claude Code's worktree-isolation refusals, in 1,086 sessions (92%). 837 sessions hit it twice or more. |
| Before a shell command | The failures are about command shape, not command names, so nothing supports this moment. |
| Failure classes | 10.1 session-attributable repeats per 100 launches. All classes: 26.3 repeat instances per 100 launches. |

**Stop condition 1 is not met.** The decision covers dispatched sessions and the coordinator.

Part A was recorded with `seldon dispatch part-complete --part A`: 261,001 tokens, 1,664 s.

## Part B: the decision and the plan

### Step 1: the decision

`docs/design/AD-036_ADDENDUM_27_what_a_session_learns_reaches_the_next_at_the_point_of_use_and_a_lesson_that_stops_being_true_is_retired.md`.

| Ruling | What it decides |
|---|---|
| R52 | The moments. |
| R53 | The trigger holds no rule: an exact key, a per-launch index read by a standard-library reader placed by the dispatcher's per-launch settings, never `.claude/settings.json` or `~/.claude`. |
| R54 | `kind: lesson` in the register, retired by `supersede` or `deprecate`, with no user-confirmed retract. |
| R55 | Capture is the RESULT's `## Lessons` lines, filed at merge by code, never refused. |
| R56 | A stale lesson is pushed marked. |
| R57 | Every push is recorded in a per-launch file, folded into an audit-only `recall_pushed` event. |

Section 5 lists the functions, one line each (trigger, reads, returns, by hand), and the readings, which are sensors
only (ADDENDUM 01 items 2 and 3). Section 6 has the hypotheses. Section 7 has what is not decided, including **its
name and whether it is a component or a layer (the operator's)** and the whole of what manages a session's context
today (ADDENDUM 02).

**Departures from the task's proposal, each grounded:**

| The task proposed | Decided instead | Why |
|---|---|---|
| A hook "runs one seldon command" | A standard-library reader of an index that seldon builds | `python -P -m seldon` starts in 0.81 s and recall takes 19.4 s, against 0.02 s for the reader. |
| Hooks installed "by the project's own `.claude/settings.json`" | The dispatcher's per-launch settings | That is where seldon's stop gate and tool gate already go. |
| A session-start hook for dispatched sessions | The launch prompt | It already is the start moment, and it is already recorded. |
| "After a failed call" | Also `PermissionDenied` | Per the hooks reference, a denial fires that event and not `PostToolUseFailure`. |
| A Desktop thread "gets R49 and R50" | Once their MCP forms exist | ADDENDUM 03 item 2. |
| Record every push in `state/prior_art_queries.jsonl` | An audit-only event for hook pushes | That log commits a line per push, which a session's worktree cannot take on every edit or failure (ADDENDUM 03 item 3: "or states why"). |

**The hypotheses** (ADDENDUM 27 section 6):

| | Baseline | Predicted | Refuted if |
|---|---|---|---|
| H1, failure push | 77% re-hit after the first refusal | at most 50% | 70% or more over 100 sessions |
| H2, launch push | 10.1 class repeats per 100 launches | at most 7.0 | 9.5 or more |
| H3, coordinator in Claude Code | 2.2 per coordinator-day (SEL-178R's reader, not re-derived) | at most 1.0 | 2.0 or more |
| H4, edit push | none | — | withdrawn if fewer than 5% of 200 pushes are used |

### Step 2: register records and verify

- **Register records.** Six `accept` records, `seldon:AD-036-R52` to `R57`, `decided_by: cc:7ac6bf92`, each sourced at
  its bullet. They were written by `docs/evidence/sel185/tools/make_records.py` (SEL-114's form) after the note was
  final, into `docs/decisions/register/pending/`. The merge numbers them.
- **`python -m seldon prior-art verify docs/design/AD-036_prior_art_receipts_gate.md`: PASS, exit 0.** It was detached
  and polled to its EXIT line, about 17 minutes.
  - Totals: 363 pass, 12 pass (superseded), 8 self-citations, 0 failed.
  - The verdict is ledger event `c6b1acd1f4e54be7b50ea14cb1f74e13`, auto-committed `258e7f88`.
  - The output is `docs/evidence/sel185/ad036_family_verify.txt`.
- **ADDENDUM 27's receipts:**
  - 4 library receipts: pass.
  - 3 internal receipts: pass.
  - 1 internal receipt, the "lessons learned active delivery decision point" hit on ADDENDUM 26, reads
    `self_citation`, as a hit inside the AD-036 family does (AD-036-R14). It does not fail.
- **Why there were two runs.** A first run, on an earlier draft, also passed (event `33618d8f`, commit `48efbc47`).
  The note was then corrected: the worktree refusals are Claude Code's own isolation (3,998 calls), not seldon's guard
  (27); and R52's "plan item 1" now reads "plan item 2". The second run is the one on the final bytes.

### Step 3: the plan

`cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md`. Each item has its test first,
its prediction and its size. None is filed.

- **P1, P2 (prerequisites):** SEL-178R's MCP forms, and `record_include`.
- **Item 1 (M):** `kind: lesson` and the launch push, with three seeded lessons. This is the smallest item that pushes
  something real.
- **Item 2 (S):** measure which event each refusal fires.
- **Item 3 (L):** the index, the failure reader and `recall_pushed`.
- **Item 4 (M):** the edit push, with staleness.
- **Item 5 (M):** capture from the RESULT.
- **Item 6 (S):** the readings in `seldon go`.
- **Item 7 (S):** the coordinator in Claude Code (factory's).

## For factory

This is ADDENDUM 01 item 4. It is filed into factory as a `**Kind:** filing`; see "Filings" below for its file. It
lists what factory needs, each item with the file it touches:

1. **`spec/factory_spec.yaml` (FAC-15).**
   - Installed checks:
     - `recall.top_n` in `seldon.yaml`;
     - `prior_art.internal.record_include`, which is false today;
     - later, the `recall.push.*` keys and the reader on the launch line.
   - Operating checks: `recall_listed` per launch today, and later `recall_pushed` per launch.
2. **`scripts/flowsheet.yaml` and `scripts/flowsheet.py` (FAC-32).**
   - One block, "Recall at the point of use", labelled by function until the operator names it.
   - Its record and its six readings (ADDENDUM 27 section 5), all sensors.
3. **`scripts/lessons.py` and `site/lessons.html`.** Show `kind: lesson` records beside `lessons.yaml`'s dispositions
   once plan item 1 lands. Whether a disposition becomes a lesson record is factory's to decide.
4. **`scripts/failure_classes.py`.** The H2 baseline reading, with its class pattern in
   `docs/evidence/sel185/tools/demand.py`.
5. **For the coordinator to run in Claude Code with these hooks (DN-024 section 3):**
   - a factory `.claude/settings.json` `SessionStart` command hook running `seldon go --brief <latest handoff>`;
   - `seldon recall --query "<a few words>"` before asking the operator;
   - `record_include` set in seldon's `seldon.yaml` (SEL-178R "For factory" item 1), so that R49 and R50 reach
     RESULTs;
   - the MCP forms of R49 and R50 (plan P1), for any thread that stays on Desktop;
   - optionally, plan items 3 and 4's readers once built.

## For the coordinator (a finding, not filed)

**Claude Code's worktree isolation refused 3,998 calls in 1,086 of 1,177 sessions in 14 days.**

- Factory's sessions account for 2,123 of those refusals. This session was refused 5 times: a heredoc, two inline
  `python -c` or `cd … &&` chains, and two compound git lines.
- It is the CLI's refusal: the text is in no seldon, factory or `~/.claude` hook. seldon's own session guard
  accounts for 27.
- Under `~/GitHub/CLAUDE.md` section 16 this is a recurring class to diagnose at its cause. The cause sits in the
  vendor's CLI. What seldon controls is the launch (the prompt and its settings).
- Plan item 1's seeded lesson is the recall answer. Whether the launch should change, for example by naming the
  refused shapes in the launch prompt today, is a separate fix task. Its baseline is `demand.json`.

## Filings

**Into factory, through `seldon cc file`:**

- File: `factory/cc_tasks/2026-12-08_filing_from_seldon_recall_at_the_point_of_use_shown_as_a_function_with_its_readings.md`.
- Task `59574dfc`, `**Kind:** filing`, commit `087e7a24`.
- It asks back:
  - (a) which of the four file items factory carries, and where;
  - (b) whether the coordinator moves to Claude Code.
- `cc file` printed "event lines were NOT committed (store_not_in_tree)". That warning is stale after the event-store
  cut-over. `git -C ~/GitHub/factory status` was clean afterwards.

## Checks

- Part A: `test -f docs/evidence/sel185/sources_read.md` and `test -f docs/evidence/sel185/mapping.md`. Both files
  exist.
- Part B: `test -f docs/design/AD-036_ADDENDUM_27_…_retired.md` exists.
- The AD-036 family verify: PASS (above).
- The whole suite was not run, as the task says. No code or test changed.

## Stop conditions

- **1, demand near zero:** not met. See Part A step 4.
- **2, a source contradicts the proposal:** three parts of the proposal were corrected to what the sources support
  (the departures above).
- **3, install nothing:**
  - No hook, plugin or component was installed. No `seldon.yaml` key was added. No code or test under `seldon/` or
    `tests/` was changed. No stop, alert or check-in was added.
  - The new files are evidence tools under `docs/evidence/sel185/tools/` (read-only), the note, its register records,
    the plan and this RESULT.
  - Outside this worktree: source copies were written to `~/kg-archive/inbox/agent_memory_2026-12-07/` (the Library
    inbox, as SEL-180 did), and the factory filing below.
- No session was stopped for spend.

Spend: 323,216 tokens at Part B's part_complete (estimate 0.5M; Part A 261,001), wall 4,309 s.
