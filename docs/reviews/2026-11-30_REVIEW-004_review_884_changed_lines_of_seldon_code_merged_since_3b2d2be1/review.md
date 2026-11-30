# REVIEW-004: seldon's code merged from 3b2d2be1 to 2869fb88, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1.md`. **Record:** `findings.yaml` beside this file. **Reviewer's report, verbatim:** `reviewer_part1.md`.

## What was covered

- `git merge-base --is-ancestor 2869fb88 main` held.
- `git diff --no-renames 3b2d2be1 2869fb88` over the task's counted globs and exclusions gave **884 changed lines in 21 files**, matching the task's count. The files: `pyproject.toml`, `seldon.yaml`, `seldon/domain/research.yaml`, `seldon/commands/{dispatch,dispatch_lane,dispatch_worktree,issue,paper,result,verify}.py`, `seldon/core/{completion_gate,desktop_commit,dispatch,events,graph,hive,lane,ooda,reference_class,stations}.py` and `seldon/paper/sync.py`. The commits are SEL-071 (REVIEW-002's smaller findings) and SEL-072 (REVIEW-003 F-01, F-02, F-09, F-11, F-12, F-14, F-15, F-20 and F-21), plus REVIEW-003's own fix of F-05.
- 884 is under the 3,000-line group limit, so there was one group: `/tmp/kt_magpie_chg/change.diff`.
- One fresh general-purpose subagent got the task's prompt in order: the scope paragraph, then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. The scope paragraph said: this worktree only, plus `~/GitHub/CLAUDE.md` and the diff; no suite; no subagents; `path:line` citations; no `cc_tasks/`, `handoffs/` or `docs/evidence/`; governing note `CLAUDE.md`.
- The subagent completed all eight lenses and the removed-guard table, using 181k tokens and 55 tool calls in 9 min 30 s. It returned 23 lens findings and a pyflakes reading.
- The worktree was at main `5ba67bf`, which is past `2869fb88`. In the counted files, that commit range changed only `seldon.yaml`, `seldon/commands/dispatch.py`, `seldon/core/controls.py` and `seldon/core/reconcile.py`. Every location in the record is a line in this snapshot, and each was re-read there.

## Verification

Each finding's live line was read. Classifier probe: `/tmp/kt_magpie_probe/p.py`, run against this branch's code with `seldon.yaml`'s declared `evidential_checks` (`pytest\b`, `seldon (?:gate run|verify)\b`).

- **F-01:** The probe returned True for `pytest --version`, `pytest --co -q`, `pytest-watch`, `bash x.sh -c pytest` and `sh -c "cd .. && pytest"`, and False for `seldon gate plan`. With no patterns declared, it returned True for `grep -e x cc_tasks/x_RESULT.md` and `env`.
- **F-03:** The Result state machine (`seldon/domain/research.yaml:1311-1316`) has a `stale -> verified` edge. The reviewer's "the remedy cannot run" is therefore wrong. The red check on a retired Result stands, so the finding is minor and PLAUSIBLE.
- **F-11 (rejected):** The reviewer said `_supervise` leaves `session_pgid` in the lease when `_run` raises after reaping its child. Reading the exception path shows otherwise. The exception unwinds through `dispatch_supervise`'s `finally` (`dispatch_worktree.py:727-728`). There `Lease.__exit__` (`seldon/core/dispatch.py:2312`) rewrites the lease body whole and drops `supervising`, `pgid` and `session_pgid`, and `_terminate_orphaned_session` (`dispatch_worktree.py:537`) signals nothing without `supervising`. So no lease is left naming a reaped pid.

### Merged findings

The 23 lens findings merged into 13 rows:

- L2-1, L2-2, L2-3, L2-4, L4-1 and L7-1 became F-01: one mechanism, the deny-list classifier, and its root cause.
- L5-1 became F-02, and L1-1 became F-03. L4-3 is the missing test for both.
- L2-5 and L4-2 became F-04.
- L2-7 and L4-4 became F-11.
- L3-1 and L6-1 became F-13.

The pyflakes reading also reported unused imports and empty f-strings at `dispatch.py:3026,3028`, `issue.py:185,461`, `paper.py:780`, `result.py:12,24,382,570` and `verify.py:26,31`. Those lines predate the diff and are not part of the reviewed change, so they have no row. The one F811 redefinition is F-07.

### Verdicts and classes

- **CONFIRMED (7):** F-01, F-02, F-04, F-07, F-10, F-12 and F-13.
- **PLAUSIBLE (6):** F-03, F-05, F-06, F-08, F-09 and F-11. Each rests on the reviewer's reading, and the read line did not contradict it, except F-11, which was shown wrong.
- **Classes:** No finding is in a class this task may fix (data_loss, unbounded_spend, operator_authority). F-01 and F-02 let a merge or a receipt rest on weaker evidence than claimed. REVIEW-003 classed that kind of finding `other` (its F-01), and this record does the same. The one finding of the data_loss kind, F-11, did not hold.

## Findings

| id | sev | verdict | location | class | disposition |
|---|---|---|---|---|---|
| F-01 | major | CONFIRMED | `seldon/commands/dispatch_worktree.py:1100` | other | queued SEL-076 |
| F-02 | major | CONFIRMED | `seldon/commands/result.py:398` | other | queued SEL-076 |
| F-03 | minor | PLAUSIBLE | `seldon/commands/verify.py:957` | other | queued SEL-076 |
| F-04 | minor | CONFIRMED | `seldon/commands/dispatch_worktree.py:93` | other | queued SEL-077 |
| F-05 | minor | PLAUSIBLE | `seldon/core/stations.py:1708` | other | queued SEL-077 |
| F-06 | minor | PLAUSIBLE | `seldon/core/lane.py:189` | other | queued SEL-077 |
| F-07 | minor | CONFIRMED | `seldon/core/dispatch.py:2605` | other | queued SEL-077 |
| F-08 | minor | PLAUSIBLE | `seldon/core/hive.py:71` | other | queued SEL-077 |
| F-09 | minor | PLAUSIBLE | `seldon/core/completion_gate.py:183` | other | queued SEL-076 |
| F-10 | minor | CONFIRMED | `seldon/commands/paper.py:243` | other | queued SEL-077 |
| F-11 | minor | PLAUSIBLE | `seldon/commands/dispatch_worktree.py:782` | other | rejected (shown wrong; see Verification) |
| F-12 | note | CONFIRMED | `seldon/commands/dispatch_worktree.py:994` | other | wont_fix (decided teardown, AD-037 ADDENDUM 09) |
| F-13 | note | CONFIRMED | `seldon.yaml:449` | other | wont_fix (seldon's own config; fails closed) |

`findings.yaml` holds each row's full summary, sources, and either its follow-up task or the evidence for declining it.

## Follow-up tasks (two, the limit)

- `cc_tasks/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.md` covers F-01, F-02, F-03 and F-09. It replaces the deny-list classifier with an allow-list of declared evidence commands, adds a planted-red test of every accepted form, requires tracked evidence and records its git blob id, and scopes the receipt check to live Results.
- `cc_tasks/2026-11-30_SEL-077_the_supervisors_inspection_record_premise_timeouts_and_the_smaller_review_004_findings.md` covers F-04, F-05, F-06, F-07, F-08 and F-10.
