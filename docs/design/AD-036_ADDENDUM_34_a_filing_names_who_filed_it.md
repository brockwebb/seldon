# AD-036 ADDENDUM 34: a filing names who filed it, and an answer to an older one names where it goes

**Date:** 2026-12-24. **Status:** Accepted. Decided in the task that builds it, SEL-285
(`cc_tasks/2026-12-23_SEL-285_filings_ba876cad_and_faa4e17e_are_answered_a_quoted_title_is_searched_and_a_filing_names_who_filed_it.md`,
filed by factory OODA-549), answering factory filing `faa4e17e`. The operator may override it afterwards.
**Number:** 34. ADDENDUM 33 was taken by SEL-282.
**Adds:** AD-036-R66 and AD-036-R67.
**Amends:** AD-036-R17 (a filing registers without candidacy headers; it now needs one line, `**Filed by:**`) and AD-036-R18 (the
answering task may name the consumer when the filing does not).
**Code:** `seldon/core/filing.py` (`unaddressed_refusal`, `repository_named`), `seldon/core/returns.py` (`resolve_all`),
`seldon/commands/cc.py` (`register_task_file`).
**Tests:** `tests/test_a_filing_names_who_filed_it.py`.
**Evidence:** `docs/evidence/filed_by/` (`red.txt`, `open_without.md`, `open_without.py`).

## 1. Why

An answer goes to the repository the filing's `**Filed by:**` line names (R18). Nothing asked for that line. On 2026-12-24, 34
of the 358 registered filings had none. All 34 were filed into squiddy, by critical-thinking-ai, whose instructions name `**Kind:** filing`
and not the second line.

The task that answers one was refused with advice to pass `--to`. `seldon cc file` has no such option, so the task was filed
without its `**Answers:**` header, and then nothing files the return. Four such filings were answered by finished squiddy tasks
ten days ago. They are still open, and critical-thinking-ai was never told.

## 2. Prior art

### External

- **Return Address** (Hohpe and Woolf, *Enterprise Integration Patterns*, 2003): a request carries the address its reply goes to,
  because the replier cannot know it otherwise. *Followed.* From memory, as R16 and ADDENDUM 32 cite it; requires verification.
- saved receipt: 5cd8788dcd7e75fd

  That search of the two graphs returned rows that match its words. By the lines it printed, none is about the pattern.

### Internal

- `filing_designs_fix` (R17): registration already refuses a malformed filing while its author can still correct it. *Followed.*
- `--to` on `seldon cc return` (R18), and its rule that it never overrides the filing's own line. *Kept,* and given a written form.
- saved receipt: 2a28a89dc9e5a0fa

## 3. Rulings

- <a id="AD-036-R66"></a>**AD-036-R66. Registration refuses a `**Kind:** filing` with no readable `**Filed by:** <repository>` line (`filing_unaddressed`), and the refusal shows the line to add.**
  1. The repository is the first name on the line, without markup or trailing punctuation. A `<placeholder>` is not a name.
  2. The name is not looked up. None of the 324 recorded names was wrong, apart from a comma two of them kept, which the reading now drops.
  3. A filing registered before this rule stays registered, and its file is not edited.
- <a id="AD-036-R67"></a>**AD-036-R67. A task that answers a filing with no `**Filed by:**` line names the consumer in its own header, `**Return to:** <repository>`, and every reader of its `**Answers:**` header uses it.**
  1. It is `--to` written in the task. One line stands for every filing the task answers, because a task has one consumer (R16).
  2. It never overrides a filing's own address. Where the two differ, the task is refused.
  3. A task already registered without the header is returned by `seldon cc return <task> --answers <repo>:<ref> --to <consumer>`,
     run once the task is merged. The refusal gives both forms.

## 4. Why refuse, and not warn

Every writer of filings in seldon can write the line. No seldon code writes a filing. Three texts tell a session how to:
`seldon go`'s Desktop section named the line already, and the help of `seldon cc file` and of `seldon_cc_file` now require it. The
grammar printed for a malformed `Kind` names it too.

A warning would be read by a session that has already filed. A refusal through `seldon cc file` removes the file, so filing again with
the line costs one call. The cost is a session that files with no line and does not try again. The refusal is an error
its session sees at once.

## 5. Why a header, and not only the command

Keeping the command alone was the other choice. It is a later step by hand, and the record shows it is missed: four answers in ten
days. A header reaches registration, the Stop gate, the return and the merge with no second step, through the one function
they share (`resolve_all`).

## 6. What it should do, and what would refute it

- New filings with no `filed_by`: 0, from 34 of 358. One refutes R66.
- Open filings without the line that a finished task answered: 6 on 2026-12-24, falling to 0 as the commands in `open_without.md` are run,
  and no new one. A new one means a task still left its `**Answers:**` header off.

Both are counted by `docs/evidence/filed_by/open_without.py`. No alarm is added. Each repository gets the rule with the seldon
release it runs on.

## 7. How it is undone

Revert the SEL-285 commit of Part B and supersede R66 and R67. A task that carries `**Return to:**` would then need `--to` again.
