# RESULT: SEL-347, a repository says what the returns it receives write, and the book's six rules are decided

**Date:** 2026-12-27. **Outcome:** done, Parts A and B.

The book can now name its graph folder once, in its own `seldon.yaml`, under `returns.received_touches`. Every return filed there
then says it writes that folder, unless the answer says otherwise, and the dispatcher keeps it apart from the book's other graph
writers.

The six rules, none taken up and no task filed:

1. **A test that loads a script leaves nothing behind:** the book's own. factory met this once and fixed it another way.
2. **No home folder or worktree in a script or config:** the book's own. seldon and factory each fixed theirs where it was.
3. **Every stopgap in a register:** the book's own. It has 15 entries; I found one stopgap in seldon and two in factory.
4. **Every config key is read, and one network rule:** the book's own scripts and web clients. squiddy owns the kit's network rule.
5. **Every generated file is current:** the book's own list. The part worth sharing is already in the task-writing skill.
6. **A chapter agrees with its sources:** the book's own.

Recall used: seldon:2026-12-27_SEL-335_an_answering_session_hears_before_it_ends_what_its_consumer_s_registra_RESULT, seldon:AD-034-R1, seldon:AD-034-R75, seldon:2026-12-03_SEL-126_a_return_written_by_seldon_cc_return_declares_itself_not_exclusive_and_filing_99960d24s_questions_are_answered_RESULT

**Failure class:** undeclared_writes | seen before: first | cause: `_with_default_touches` writes only the return's own evidence folder, and the headers a return takes by default are read from the answering repository's configuration, so the receiving repository, which knows what its returns write, has nowhere to say it (record: seldon/core/returns.py `default_touches`, `_with_default_touches` and the `returns.headers` line of `judge_return`) | change: removes the cause | sfv: unclassed

## Part A: was it worth the waiting?

Such a line makes every return wait for the book's graph writers, also a return that writes no graph file. So the cost was counted
first, over the book's returns since 2026-12-18. The prediction and the rule that decides were committed before the count ran.

| | Predicted | Read |
|---|---|---|
| Returns that ran on the default Touches | 20 | 13 |
| Of them, wrote the graph | 10 | 10 |
| Pairs of tasks held apart | not predicted | 69 |
| Of them, both wrote the graph | more than half | 38 (55 %) |

- **It passed the rule, narrowly.** The 31 pairs that waited for nothing all have one of three returns in them: CTAI-087, 176 or 187.
- **An answering session can spare its return the wait** by setting `Touches` in its section. The convention now says so.
- **Limits.** The book had one lane until 2026-12-25, so most pairs are what two lanes would have met. The count is of pairs, not
  of time lost.

What the change does:

- **Unchanged:** a section's own Touches, an `Exclusive: yes` return, one with nothing to build, and every return to a repository without
  the key. The tests compare those texts with the ones from before, leaving out only the commit line.
- **A value that does not read** is refused by the Stop gate and by `seldon cc return --dry-run`. The message names the key and the entry,
  and says to set `Touches` in the section, so the session can end without waiting for the consumer to fix its file.
- **Older releases** load a `seldon.yaml` holding the key and ignore it. 13 of the 15 built releases were seen to. The other two
  refuse the book's file as it is today, for a different key, and the book runs neither.

The ruling is AD-036 ADDENDUM 37 (Amendment 37.1 of AD-036-R16), with its record in the decision register.

## Part B

`docs/evidence/book_rules_decided/rules.md` has the reasons and names the tests. I read the book's tests and looked for the same check
in seldon's by what it does. The other repositories were searched for the fault, not read whole.

A second repository has met rules 1, 2 and 4. Each fixed it for its own code, and I found no later case that a shared check would have
caught.

## Tests

- `tests/test_a_repository_says_what_its_returns_write.py` was written first and failed first (`red.txt`). It now has 16 tests, all passing.
- 354 tests in 22 files pass: the files that write or judge returns, the Stop gate's section check, the decision register and the
  dispatcher's serial transcript. `seldon prior-art verify` passes on the addendum.
- The whole suite was not run; the merge gate selects for this change.

## For the next check-in

- **The number to watch:** the book's merged returns that wrote its graph undeclared. Ten of thirteen before; wanted zero once
  its key is in. `docs/evidence/what_a_return_writes/replay.py --repo ~/GitHub/critical-thinking-ai` prints it.
- **When to drop the key:** if more than half of the pairs that script lists waited for nothing.

**Files outside Touches:** the prior-art logs under `state/`, written by the search command.

## For critical-thinking-ai

**Title:** the book's seldon.yaml names the graph as what its returns write
**Edit needed:** add `returns.received_touches` to `seldon.yaml`, so a return no longer runs beside another graph writer
**Touches:** seldon.yaml, docs/evidence/two_lanes/

1. Add this block at the top level of `seldon.yaml`:

   ```yaml
   returns:
     # seldon AD-036 ADDENDUM 37 (SEL-347): what the returns filed here write. Each return whose answer sets no Touches of
     # its own names these paths too, so it never runs beside another task that writes the graph.
     received_touches:
     - graphs/critical-thinking-evidence/
   ```

2. In `docs/evidence/two_lanes/opt_in.md`, under "How two writers of the graph are kept apart", say that a return now names the graph
   by this key. A `writes` edge added by hand is still needed for a return filed before the key took effect, if it writes the graph
   and its Touches does not say so.

**When it takes effect.** The answering repository writes the return, so its seldon release decides. squiddy and seldon follow the
newest release, so theirs change when SEL-347's release is promoted. factory's change when factory moves to it. Until then the key
is ignored, and adding it early is safe.

**What it costs.** Since 2026-12-18, 31 of 69 pairs would have waited for nothing. If that is too much, delete the key.

**The second filing (`0cc5efbf`).** All six rules stay yours, and there is no test to drop: seldon holds none of them whole. The
reasons are in seldon's `docs/evidence/book_rules_decided/rules.md`.
