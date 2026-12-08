# RESULT: SEL-191, the global CLAUDE.md is thinned to what every session needs, and the rest is proposed as skills

**Outcome.** The proposed file comes to 176 lines, 1,853 words and 12,306 bytes. The live file is 298 lines, 3,235
words and 21,085 bytes, so the proposal is 41% to 43% smaller. `classification.csv` has 150 rows and none has an empty
destination. Five new skills and one changed skill are written out in full. Nothing outside `docs/evidence/sel191/` was
changed: not the live `~/GitHub/CLAUDE.md`, and nothing under `~/GitHub/claude-skills/`. No test suite was run.

Recall used: none. (Of the three recall hits, SEL-186 is about the merge gate's budget, SEL-071 changed seldon's own
CLAUDE.md and not the global one, and AD-038-R16 is the OODA pass. None bears on what belongs in an always-loaded
file. SEL-185's RESULT, which the task names as prior art, was read. Its point is that lessons are pushed at the point
of use, and that matches the skill split. It did not change any classification, because the live file holds rules,
not lessons.)

## Counts

| | Lines | Words | Bytes |
|---|---:|---:|---:|
| `~/GitHub/CLAUDE.md` (live, sha256 `7d7cd780…2930`) | 298 | 3,235 | 21,085 |
| `docs/evidence/sel191/CLAUDE.proposed.md` | 176 | 1,853 | 12,306 |

- **What the move adds back.** The five new skill descriptions add 1,326 bytes to every session's skill listing.
- **Net saving.** About 7,450 bytes always loaded.
- **Saved twice where `seldon go` runs.** `seldon go` prints the whole file (`seldon/commands/go.py:1269`), so sessions
  that run it save the same amount a second time.

## Hypothesis: confirmed

**The test.** The hypothesis is refuted if more than 200 lines are classed "every session".

**The count.** 188 live lines are classed `keep`, and that includes blank lines and separators. The proposed file is
176 lines, under the vendor's target of "under 200 lines per CLAUDE.md file" (`criteria.md` C1.1, from
code.claude.com/docs/en/memory).

**Nothing lost.** `check_moved_text.py` finds every kept or moved line verbatim at its destination except 14. All 14
are deliberate edits and are listed in `diff_summary.md`: renumbering, cross-references fixed to name the file or
skill, two stale clauses dropped, and the tool names corrected.

## What `doctor` said (`docs/evidence/sel191/doctor_output.md`, verbatim)

**`claude doctor`** (Claude Code 2.1.337, exit 0) checks the installation only. It reported "No installation issues
found." It does not read instruction files.

**The instruction audit is `/doctor prompt-audit`.** It ran headless as
`claude -p "/doctor prompt-audit <path>" --permission-mode plan`, so it could not edit anything.

- **`~/GitHub/CLAUDE.md`: "Mostly clean."** It made 11 findings: 3 high, 6 medium, 2 low. Taken up here:
  - finding 1: the §7.5 cross-reference to §14 was wrong. Corrected in the `reading-prior-art` skill.
  - finding 2: the "earlier gitignored rule ... withdrawn" sentence. Dropped as stale.
  - finding 8: `str_replace` should be `Edit`/`Write`. Corrected in §14.

  Not taken up, because they reword rules the operator wrote and this task keeps the operator's wording for what stays:
  - findings 3 to 7: history and emphasis wording in §6.1, the header, §1, §15 and §10.
  - findings 10 and 11: low-confidence flags.
- **`~/GitHub/claude-skills/skills`: "mostly in good shape".** There is one high finding: `writing-great-skills/GLOSSARY.md`
  misstates how a skill is made user-only. There are three medium findings and seven low flags. One low flag says
  `fixing-a-fault` cites "section 7.5" by number. That reference is changed here, because §7.5 moves to a skill. Nothing
  else from this audit is applied; the skills repository is out of this task's write scope.

## The five largest moves

| Live lines | Bytes | From | To |
|---|---:|---|---|
| 255-273 | 3,179 | §15 checkpoint/restart, the 8 rules and the obligations | new skill `checkpointed-runs`. The §15 heading stays, with the scope list as the trigger. |
| 132-141 | 2,086 | §7.5 prior-art decomposition | new skill `reading-prior-art`. The always-true rule is already in `~/.claude/CLAUDE.md` §1 and the doctrine hook. |
| 187-199, 239-240, 280-283 | 1,551 | §11 task standards, §14 dispatch rule, §16 machinery-task line | new skill `writing-a-cc-task` |
| 208-228 | 1,262 | §13 paper authoring | new skill `paper-authoring`. The §13 heading stays, keeping "never write a literal research number" as the guard. |
| 77-92, 105-112 | 1,019 | §6 layout tree and naming conventions | new skill `project-conventions`. §6.1 and Git Hygiene stay. |

Bytes are of the live line ranges, blank lines and separators included; per-row bytes are in `classification.csv`.

**Every numbered heading stays.** There are at least 46 references in other repositories to "`~/GitHub/CLAUDE.md`
section N". Each moved section keeps its heading and one line naming the skill, its path and its trigger.

**Why the path is given.** A Desktop thread does not load this file through Claude Code. It reads it through
`seldon go`, so it reaches a skill by reading the `SKILL.md` at that path.

## Found untrue or unsettled in the live file, not settled by this task

1. **§11 and §14 disagree about rewriting a whole file.** §11 line 195 says to always use a new filename. §14 lines
   235-237 allow an announced end-to-end rewrite. This is prompt-audit finding 9. Both rules are carried as they are:
   §11's goes into `writing-a-cc-task` and §14's stays in the file. Which one wins is a ruling for the operator.
2. **The header says "No exceptions."** §1 states an exception (the time-boxed spike). This is audit finding 4.
3. **§5 line 68.** "If you refactor and tests break, the tests were wrong" can lead a model to rewrite tests after a
   refactor that did change behaviour. This is audit flag 10.
4. **§12 names Hermes and LeStat.** Neither has a repository under `~/GitHub` nor a row in `factory/registry.md`. The
   names are kept, because the rule is about not renaming, but the examples are dated.
5. **§10's "Until tooling automates this" and "Commit and push".** A dispatched session is told by its launch prompt not
   to push and not to complete. The more specific launch prompt governs, but the global file does not say so.
6. **The file is loaded twice in sessions that run `seldon go`.** Claude Code loads it as an ancestor CLAUDE.md, and
   `seldon go` prints it again unless `--brief` is passed. This is outside this task's scope, but it doubles the cost
   this task cuts.
7. **The skills repository's own errors** (`doctor_output.md` 3b), most importantly the GLOSSARY's statement about
   user-only skills.
8. **"bank" and "Library".** The task's Observed section names them as missing from the table. Neither was found as a
   repository under `~/GitHub` or as a registry row, so nothing is stated about them. The table is replaced by a pointer
   to `factory/registry.md`.

## Departures

- **One fetch left the network allowlist.** claude.com answers the blog post's URL with an HTTP 308 redirect to
  claude.dev, which is not on the allowlist, and curl followed it. The page is the named article and is held, and the
  deviation is recorded in `docs/evidence/sel191/sources/README.md`.
- **The task names `claude doctor`.** That command is the installation check only. The instruction audit the vendor
  describes is `/doctor prompt-audit`. Both were run and both outputs are recorded.
- **An extra source was held.** `code.claude.com/docs/en/best-practices` is held because the skills page points to its
  "Keep CLAUDE.md short" section for the conciseness test.

- **The stop gate went red in round 1 on a test this task cannot reach.** The red was
  `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py::test_the_wall_ceiling_starts_no_new_unit_and_keeps_the_rows`
  (1 failed, 421 passed). The task changes no code; its whole diff is `docs/evidence/sel191/` and this RESULT.
  - **Load-sensitive by design.** The test asserts exactly one unit ran under a 0.1 s `wall_ceiling_s`, so a loaded
    machine can change the count. This is the sub-second timer race already recorded for SEL-154.
  - **Passes on its own.** Run alone with `-p no:randomly`, the file passed 18 of 18 in 262 s.
  - **Not fixed here.** Changing the test is outside this task's `Touches`; it is left for whoever next owns
    `gate_reach`.

## Install

`diff_summary.md` "Install steps" gives the steps as numbered shell commands, to run in order after this branch merges:

1. Copy the skills into `~/GitHub/claude-skills/skills/`.
2. Run `install.sh` and commit there.
3. Back up the live file.
4. Copy `CLAUDE.proposed.md` over it and check `176 1853 12306`.
5. Check `/context all` and `/skills`.
6. To undo, copy the backup back.

## Evidence

All in `docs/evidence/sel191/`:

- `sources/` and its `README.md` (URLs, dates, sha256)
- `criteria.md`
- `doctor_output.md`
- `classification.csv`, from `build_classification.py`, which refuses to write unless every line is covered once with a
  destination
- `check_moved_text.py`
- `CLAUDE.proposed.md`
- `skills/<name>/SKILL.md`, six files
- `diff_summary.md`

## Spend

- **Model calls by tools:** two headless `claude -p` prompt-audit runs. The CLI's text output does not report their
  tokens.
- **This session:** at Part A's `part_complete` (`048c8757`), 190,525 tokens and 1,424 s of wall time, against an
  estimate of 0.6M.
