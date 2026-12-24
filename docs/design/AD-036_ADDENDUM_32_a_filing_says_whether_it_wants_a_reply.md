# AD-036 ADDENDUM 32: a filing says whether it wants a reply, and a return waits only on what it needs

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-284
(`cc_tasks/2026-12-23_SEL-284_filings_fae0daba_and_b7971d42_are_answered_an_answer_nobody_acts_on_starts_no_session.md`, filed by
factory OODA-547), answering factory filing `fae0daba`. The operator may override it afterwards.
**Number:** 32, left free by ADDENDUM 33.
**Adds:** AD-036-R64 and AD-036-R65.
**Amends:** the clause of AD-036-R16, R33 and R35 that puts a return behind the consumer's latest open task (R65).
**Code:** `seldon/core/dispatch.py` (`parse_reply`), `seldon/core/returns.py` (`reply_unwanted`, `after_refusal`, `section_refusal`,
`write_return`, `render`).
**Tests:** `tests/test_an_answer_no_one_acts_on_starts_no_session.py`.
**Evidence:** `docs/evidence/returns_wanted/` (`red.txt`, `replay.md`, `replay.py`).

## 1. Why

Every answered filing made a task in the repository that filed it. Factory's DIAG-033 counted 175 of them, 14.2M tokens. Of the
150 that finished, 38 ran a check that found nothing and 3 only acknowledged. No code asked whether the filer wanted a reply.

Each return was also written behind whatever task the consumer had registered last. 136 of the 175 waited behind a task
their text never names, 1,865 hours in all. SEL-052, SEL-258, SEL-261 and SEL-262 each took one kind of task off the list of
those a return could be put behind. All four judged at filing, so a hold placed later, or a chain of returns, still held one.

## 2. Prior art

### External

- **Request-Reply with a Return Address** (Hohpe and Woolf, *Enterprise Integration Patterns*, 2003), which R16 already
  implements: a message that wants no reply carries no return address. *Followed,* with one departure. The filing keeps its
  address (`**Filed by:**`) and says no separately, because the answer is still recorded in the filer's repository, and an
  answer may need work there. From memory and as the filing cites it; requires verification.
- **systemd `After=`**, as DIAG-033 cites it: it orders two units that are both being started and does not require either.
  *Followed:* order without a need is not written as a wait. Requires verification.
- saved receipt: 2938d28b18a002e8

  That search of the two graphs returned rows that match its words. By the lines it printed, none is about either pattern.

### Internal

- AD-029: `precedes` is a finish-to-start dependency. *Followed:* a return's place behind an unrelated task was never one.
- SEL-052 (`Nothing to build:`), R35 (the wait on the producer). *Kept,* and now the only two things code decides by itself.
- saved receipt: 0304578afd7e7476

## 3. Rulings

- <a id="AD-036-R64"></a>**AD-036-R64. A filing may say `**Reply wanted:** no`, and the return that answers it is then closed at filing and starts no session, unless the answering section says `**Edit needed:** <what changes>`.**
  1. The header is `yes` or `no`, and absent means yes. Registration refuses a filing with any other value (`reply_unparsable`).
  2. The return is still written and registered in the consumer, with the answer in it, and is completed at once, as a
     `**Nothing to build:**` return is. The filing closes as before.
  3. A return that answers several filings is closed at filing only when every one of them says no.
  4. `**Edit needed:**` makes the return a task whatever the filing says: the filer declined a reply, not work it has to do.
     `**Nothing to build:**` closes it whatever the filing says. A section with both is refused.
- <a id="AD-036-R65"></a>**AD-036-R65. A return waits on its answering task until that task finishes (R35), and on what its section's `**After:**` names; it is never put behind another open task of the consumer's.**
  The section may now set `**After:**`. The Stop gate resolves it in the consumer's graph, so a name that resolves to no task,
  or to a filing, is refused while the session can still correct it.

## 4. What the old order protected, and why it is safe to drop

- **The consumer's own order of work** (ADDENDUM 09, detail 4). Its dispatcher launches the oldest task that can run first
  (`dispatch.fifo`), so a return still stands behind older work. It no longer stands behind work that cannot run.
- **Two tasks writing the same files.** The wait never covered this: it named one task, not every open one. What does cover it
  is the consumer's own rule. All seven consumers read on 2026-12-23 run one build task at a time (`max_parallel: 1`). With more, a return declares
  `Exclusive` and `Touches` (SEL-126), and the merge runs the tests again when main changed a file the branch changed.
- **Applying code that is not on main yet.** That is R35, which stays.
- **AD-029, SEL-052, SEL-258, SEL-261, SEL-262.** They narrowed the choice of predecessor. With no choice left to make,
  `latest_open` and the readers under it are removed. R33's other half stays: registration refuses an `After:` that names a filing.

Six of the 142 local waits were behind a task the return's text does name. Read by hand, one needed the order, and it was written by
hand (`replay.md`). A session that needs an order now writes it.

## 5. The filing's four recommendations

| | Decision | Reason |
|---|---|---|
| 1. A filing says whether it wants a reply | built, R64 | |
| 2. Consumer-side checks that code runs at the merge | deferred | Not small. The producer's merge would run commands in another repository's tree, with that repository's environment and time limits, and needs a rule for a check that fails because of the consumer's own state. R64 may remove most of the need. |
| 3. No predecessor from the latest open task | built, R65 | |
| 4. A finding names its task | built as an instruction, not a check | The return's Part A now asks for a `## Filed` heading naming the task or issue that carries a finding. No code can tell that a RESULT holds a finding it did not file. |

**What reopens 2:** DIAG-033's count, repeated over returns registered after this lands, still finds a quarter or more of the finished
ones running a check that finds nothing (38 of 150 before). **What reopens 4:** the same count still finds more than half of
the findings left in a RESULT (15 of 27 before).

## 6. What it should do, and what would refute it

- Returns waiting on a consumer's task their section does not name: 0, from 136 of 175. One such return refutes it.
- Returns that start a session and do nothing: fewer than the 41 of 150 before. This depends on filers writing the header, so
  `seldon go` and the protocol both name it. `**Nothing to build:**` fell out of use after 2026-12-09, and the protocol had never named it.

Both are read by factory's `docs/evidence/diag033/count_returns.py`. No alarm is added.

## 7. How it is undone

Revert the SEL-284 commit and supersede R64 and R65. Returns already filed keep the headers they were written with.
