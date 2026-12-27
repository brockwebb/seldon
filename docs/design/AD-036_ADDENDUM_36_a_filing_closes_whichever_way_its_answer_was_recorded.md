# AD-036 ADDENDUM 36: a filing closes whichever way its answer was recorded

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-342
(`cc_tasks/2026-12-27_SEL-342_filings_a5da8238_and_c5d8f1b8_are_answered_every_way_of_answering_a_filing_closes_it.md`), answering
factory filings `a5da8238` and `c5d8f1b8`. The operator may override it afterwards.
**Amends:** AD-036-R17 (Amendment 36.1) and AD-036-R16 (Amendment 36.2). No new ruling.
**Reads, does not amend:** AD-036-R36 (one return answers every filing its task answers), AD-036 ADDENDUM 24 (a return closes its
filings when its task merges).
**Code:** `seldon/core/returns.py` (`resolve_all`, `plan_carry`, `settle_carry`); `seldon/core/artifacts.py` (`transition_task`);
`seldon/commands/dispatch_worktree.py` (`_file_return_at_merge`); `seldon/mcp_server.py` (`_mcp_terminal_transition`).
**Tests:** `tests/test_every_way_of_answering_a_filing_closes_it.py`.
**Evidence:** `docs/evidence/filing_closes_every_way/` (`red.txt`, `left_open.md`, `survey.py`).

## 1. What was wrong

What a task answers is kept in two places: its file's `**Answers:**` header, and the `answers_external` record in the graph. The
record holds more. A session adds to it with `seldon cc return --answers`. Two readers lost what only the record held:

- **The merge** looked at the header first and stopped when there was none. arnold's task `7420c207` had named two filings through
  `--answers`. Both stayed open after it merged.
- **The supersede** never read the record. SEL-110 answered a filing and was replaced by SEL-122, whose file had no header. No
  return was owed, and the filing stayed open.

A look over every registered graph on 2026-12-27 found five more filings left open: two in seldon, one in factory and two in
icsp_notebook. Four are the first kind and one is the second.

## 2. Prior art

### Internal

- SEL-152's ruling on `c5d8f1b8` (`docs/evidence/filing_rulings_2026_12_05/rulings.md`, "Filing 7"): carry the record at the
  supersede, and do not refuse a replay without the header. *Followed.*
- SEL-082 (`merge_answers`) and SEL-111 (`close_at_merge`): the record, and the closing that reads it. *Used as they are.*
- SEL-007: a transition's events go down in one append. *Followed:* the carried record is in the supersede's own append.
- saved receipt: 14c489c75557ff60

### External

The task names no outside source, because both fixes use code that exists.

- saved receipt: 0ffdfafde83a5251

  That search returned rows that match its words. By the lines it printed, none is about passing an owed reply to a replacement.

## 3. The rulings, as amended

<a id="AD-036-R17-SEL-342"></a>Amendment 36.1, of AD-036-R17: What a task answers is what its `**Answers:**` header names and what its `answers_external` record names. The merged finish, `seldon cc complete`, `seldon cc return` and the Stop gate read both. A task with neither owes nothing and its merge does nothing.

<a id="AD-036-R16-SEL-342"></a>Amendment 36.2, of AD-036-R16: When a task is superseded by another, the filings it was to answer and that are still open go onto the other task's record, in the same append as the supersede. The other task then owes the return, as the first one did. The command prints what moved. Nothing here refuses a supersede.

## 4. What happens in each case of a supersede

| Case | What happens |
|---|---|
| A filing is already closed | It is not carried; it has its answer |
| The old task had filed its return | The new task files its own. The old return names a branch that did not merge, and waits on the old task for good. The command names it, so the consumer can close it |
| The new task answers a filing from another repository | Not carried, because a task has one return. The command says which filings stay open |
| The new task is finished and has filed its return | The filings close at once by that return, since no merge is to come |
| The new task is finished and has filed no return | They are carried, and the command names the `seldon cc return` to run |
| The new task is withdrawn, superseded or rejected, is not a task, or none is named | Not carried. The command says which filings stay open |
| The old file's header does not resolve | What the record holds is carried, and the command says what could not be read |

**Every path is covered at one place.** `seldon task supersede`, `seldon task update --state superseded` and the MCP tool
`seldon_task_supersede` all go through `transition_task`, where this is done. The MCP tool `seldon_task_update` refuses the state.
The dispatcher supersedes nothing itself; factory's check-ins use the command.

## 5. What follows from it

- **A task with no header can now be held `return_unfiled`.** That is R16's own rule, reached by a task that carries another's
  answer. No new stop was added.
- **A record that names a filing with no `**Filed by:**` line cannot be resolved,** so a task holding one would be refused. No open
  filing in any registered graph lacks the line, and registration has refused one since AD-036-R66.
- **A withdrawn task's filings are not looked at.** Withdrawing says the premise was false, and nobody takes the work over.

## 6. What to watch

Filings still open whose answering task is completed or superseded. It was five on 2026-12-27. `survey.py` prints it over every
registered graph. Wanted: none added after the release that holds this is `current` in the answering repository.
