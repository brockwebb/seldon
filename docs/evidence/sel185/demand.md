# SEL-185 Part A step 4: how often a pushed lesson would have applied

**Window:** dispatched sessions launched 2026-11-24 to 2026-12-07 (14 days), across factory's portfolio.
**Tools:**

- `tools/demand.py`, read-only with no model call, 47 s wall. Output: `demand.json`.
- `tools/sample_lessons.py`. Output: `lesson_sample.txt`.
- `tools/guard_by_repo.py`. Output: `guard_by_repo.txt`.

**Sources:**

- each repository's event store (`dispatch_launched`) and each launch's stream-json log;
- RESULT files, timed by the commit that added them;
- the decision registers;
- Claude Code's auto-memory notes for each repository;
- factory `state/failure_classes.json`, generated 2026-12-08T11:47:30Z.

## The sessions

| | |
|---|---|
| Sessions | **1,177**: factory 704, seldon 174, critical-thinking-ai 145, squiddy 99, hazbrief-mcp 45, aacps-ai-policy 9, ai-readiness-kg 1. arnold and icsp_notebook had none. |
| Tool calls | 107,704, of which 87,121 Bash. |
| Sessions that edited at least one file | 833 (5,522 files). Noise paths (RECALL-001's `selection.noise_paths`) are excluded. |
| Failed tool calls | 5,459, in 1,114 sessions. |

## Moment 1: before an edit to a file

A session counts when it edited a file whose exact repository-relative path appears in a record that entered the record
before the launch and is not the task's own. Only *specific* files count: those named by 1 to 12 records. The cut is
RECALL-001's `max_tasks_per_file`.

| Record that names the file | Sessions | Share of 1,177 |
|---|---|---|
| A RESULT, anywhere in it | 471 | 40% |
| A RESULT's lesson sections only (heading matches `lesson\|trap\|wrong\|surpris\|gotcha\|pitfall\|friction\|dogfood\|caveat\|correction\|mistake\|learn\|departure`) | **179** | **15%** |
| A decision record | 319 | 27% |
| An auto-memory note | 126 | 11% |

- **Precision, by hand.** A seeded sample of 12 of the 270 (session, file, lesson section) pairs is in
  `lesson_sample.txt` (seed 185).
  - About 5 of 12 bear on the edit: a defect stated against the same function or lines, or a rule about the template
    being edited.
  - About 7 do not: a passing mention, a "not amended" note, or a line-numbered claim from September that is likely
    stale.
  - So roughly **6 to 7% of sessions** would have received a lesson that bears on what they were editing.
- **Prior measurement, from this repository.** SEL-061 counted how often a session opened a RECALL-001 hit, by why the
  hit was chosen.
  - A file-history hit (an earlier RESULT whose task changed a file this task names) was opened **5.0%** of the time
    (n 398).
  - A cited hit was opened 17.8% of the time (n 3,810). The previous task's RESULT in the series was opened 20.6% of
    the time even by sessions not handed it (n 637). The source is `seldon/core/recall.py`'s stage 0 comment.
  - Pointing at a RESULT because it touched the same file is the weakest reason RECALL-001 has measured.
  - So a file-moment push should carry the **lesson's text**, not a pointer to a RESULT.

**Reading:** the demand is real but modest. It is not near zero.

## Moment 2: after a failed call

A failure is a **re-hit** when its error signature (first informative line, lower case, paths, digits and hex masked)
appeared earlier in a session of another task (history from 2026-11-10).

- **4,802 of 5,459 failed calls (88%) are re-hits**, in 1,108 of 1,177 sessions.
- One error dominates: **the worktree isolation guard's and the session guard's refusals.**
  - 4,010 calls, 73% of all failed calls.
  - 1,086 of 1,177 sessions (92%) hit at least one.
  - 837 sessions hit two or more, and 228 hit six or more. This session hit it three times.
- **Per repository** (`guard_by_repo.txt`):

  | Repository | Sessions hit | Median per session |
  |---|---|---|
  | factory | 91% | 2 |
  | seldon | 93% | 3 |
  | critical-thinking-ai | 92% | 4 |
  | squiddy | 97% | 4 |
  | hazbrief-mcp | 98% | 4 |

  - **Each of these five repositories' auto-memory index, which Claude Code loads at every session start, already names
    the guard** (seldon: "Worktree git guard shapes — compound git commands refused; split them, write scripts").
  - The refusal text itself says "Split it into plain, separate commands".
- **Reading.**
  - The most frequent known failure re-occurs although its lesson is pushed twice: as a title at start, and as the
    refusal's own text at the moment.
  - A one-line title at start does not change what the session does. Neither does a generic instruction at failure.
  - What the record holds and neither push carries is the **specific workaround for the shape just refused**: write the
    edit with the Edit tool; put compound or git-naming shell into a `/tmp` script run as one plain command; no
    heredoc, no `cd … &&`, no `/Users/…/GitHub` path in a chain.
- **Whose refusal it is.** Split by text (`/tmp/sel185/guard_split.py`, all failed calls, not only re-hits):
  - 3,998 calls in 1,086 sessions are **Claude Code's own worktree isolation**, which the CLI enforces when it is
    launched with `--worktree`. The text "too complex to verify" is in no seldon, factory or `~/.claude` hook file.
  - 27 calls in 23 sessions are seldon's session guard (`dispatch.guard.deny_paths`).
  - So the cause sits in the vendor's CLI. What seldon owns is the launch: its prompt and its settings.
- **The cause is not a recall gap.** The guard refuses ordinary shapes. `~/GitHub/CLAUDE.md` section 16 says a recurring
  class is diagnosed at its cause. That is a separate finding, given to the coordinator in the RESULT, and not decided
  here.
- The next most frequent re-hits:
  - `command timed out` (254);
  - Python tracebacks (105, generic);
  - `ugrep: … no such file` (42);
  - `string to replace not found` (25);
  - `seldon commit gate: … finding(s)` (22);
  - `usage: python -m seldon task number` (19).

## Moment 3: before a shell command

- The article keys this moment on **command names** ("npm test"). seldon's dominant command failure is not about a
  command name. It is about a command's **shape** (compound, heredoc, a path in a chain).
  - A name-keyed lookup would not catch it.
  - A shape check before the call is what the guard already is.
- 87,121 Bash calls in 14 days. A fresh `python -P -m seldon` costs 0.81 s just to start (median of 5). That is about
  20 hours of added wait per 14 days if every Bash call started one.
- **Reading:** no evidence that this moment earns a place now.

## Failure classes already on record: the dispatched-session baseline

From `state/failure_classes.json`:

- **All classes.** 356 instances fell in the window. 310 of them (87%) are repeats, meaning the class had an instance
  from another task earlier. That is **26.3 repeat instances per 100 launches**, in 180 distinct tasks (15.3 per 100).
- **Classes a session's own conduct can cause** (`check_unrunnable|stop_gate_unpassed|session_failed|uncommitted_changes|lane_wrote_outside|return_unfiled|dirty_tree:task_or_design_write|classifier_breaker`):
  **119 repeat instances, 10.1 per 100 launches.** This is the baseline the hypothesis uses.
- The rest are the dispatcher's own re-gates and the spend band, which no session push can change.

## Coordinator baseline (not re-derived; ADDENDUM 03 item 4)

SEL-178R measured this with `docs/evidence/sel178/tools/item3_went_wrong_lists.py`:

- **3 class A items (4 questions) in 13 coordinator handoffs**, 2026-11-26 to 2026-12-07;
- class A and B together, **2.2 per coordinator-day**;
- both figures are a lower bound.

## Stop condition 1

**Not met.** Demand for dispatched sessions is not near zero:

- failure re-hits: 92% of sessions;
- a bearing lesson on an edited file: about 6 to 7% of sessions;
- session-attributable class repeats: 10.1 per 100 launches.

The decision covers dispatched sessions and the coordinator.

## Limits of this count

- Exact-path matching misses lessons written about a function or a concept, so moment 1's count is low. A mention is
  not a lesson, so it is also high. The hand sample estimates the net effect, and n is 12.
- An error signature is the first line. Two different errors with the same first line count as one.
- Auto-memory notes are dated by their `modified:` stamp (never before creation), so the memory row is conservative.
- 704 of the 1,177 sessions are factory's, most of them short OODA and check-in tasks.
