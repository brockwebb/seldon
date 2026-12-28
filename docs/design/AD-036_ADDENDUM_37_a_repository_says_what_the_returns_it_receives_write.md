# AD-036 ADDENDUM 37: a repository says what the returns it receives write

**Date:** 2026-12-27. **Status:** Accepted. Written by SEL-347
(`cc_tasks/2026-12-27_SEL-347_filings_e75d03c7_and_0cc5efbf_are_answered_a_repository_says_what_the.md`), answering
critical-thinking-ai's filing e75d03c7.
**Amends:** AD-036-R16 (Amendment 37.1): what a return's Touches names. No new ruling.
**Reads, does not amend:** AD-034-R1 (independence is declared, never inferred); AD-034-R49 (a `dispatch.resources` entry
binds only a task that names it); AD-034-R75 (`dispatch.one_at_a_time`); AD-036 ADDENDUM 35 (the return is judged under the
consumer's own configuration).
**Code:** `seldon/core/returns.py` (`received_touches`, `_with_default_touches`, `judge_return`).
**Tests:** `tests/test_a_repository_says_what_its_returns_write.py`; `tests/test_sel126_return_declares_its_concurrency.py`.
**Evidence:** `docs/evidence/what_a_return_writes/` (`prediction.md`, `replay.md`, `replay.py`, `red.txt`,
`older_releases_load_the_key.txt`).

## 1. What was wrong

A return whose section sets no Touches says it writes only `docs/evidence/<its token>/`. Its other default headers come from
the answering repository's `seldon.yaml`. The repository that receives it knows what its returns write, and had nowhere to say so.

critical-thinking-ai runs two tasks at once, and its rule is that two tasks that write its graph never run together. Since
2026-12-18 thirteen of its returns ran on the default line, and ten of them wrote the graph. No collision is on record.

## 2. Prior art

### Internal

- SEL-126 (`default_touches`): a return names its own evidence folder, because that is all the writer knows. *Followed*, and
  still what a consumer that says nothing gets.
- AD-034-R1: independence is declared, by resource. *Followed:* the consumer declares it, and nothing is read from the
  return's words.
- AD-034-R75: a project names a path once, for all its tasks. *Followed* for the form. That key does not serve here: it is met
  through each task's Touches, and the return's Touches is what was missing.
- saved receipt: 76e5a96afd354d38

### External

- AD-034 ADDENDUM 22 section 2 holds the work on declared and measured write sets. *Followed:* a declaration that is too wide
  costs waiting, so the waiting was counted before this was built. The task's Network line is `none`; nothing was fetched.
- saved receipt: eb9b90efd44d91d0

  By the lines that search printed, no row is about who declares a job's writes.

## 3. The ruling, as amended

<a id="AD-036-R16-SEL-347"></a>Amendment 37.1, of AD-036-R16: A repository may name, in `returns.received_touches` of its own `seldon.yaml`, the paths that the returns it receives write. A return written there names them in its Touches, beside its own evidence directory, when the answer's section sets no Touches. A Touches the section sets stays as written, and a return that is exclusive or has nothing to build is unchanged. A repository without the key gets the return it got before. The value is a list, and each entry is one item of a Touches line, read by that line's grammar. A value that does not read is refused in words by the Stop gate, `seldon cc return --dry-run` and the finish, and the words give the session its way on: set Touches in the section.

## 4. What follows from it

- **The cost is waiting.** Every such return waits for each task that writes the named paths, also a return that writes
  none of them. In the replay 38 of 69 pairs needed the wait and 31 did not. All 31 have one of three returns in them.
- **The way out is the section's own line.** An answering session that knows its return writes nothing there says so in
  Touches. The convention tells it to.
- **It follows the answering repository's release.** The return is written by the seldon that repository runs. An older release
  loads a `seldon.yaml` holding the key and ignores it, so the return is then as it was before.
- **It reads the primary checkout's file,** as the rest of the consumer's configuration is read. Returns already filed keep their line.
- **`returns.headers` is another repository's word.** It is read where the answer is written, for all that repository's returns.
  Its Touches is not the section's, so the consumer's paths are added to it.
- **Why a malformed value holds the session** when an unreadable configuration does not (ADDENDUM 35): the session can put this
  one right in its own section. Left to the finish, it would block the task after the session had gone.
- **Rejected: an entry in the consumer's `dispatch.resources`.** It binds only a task that names it (AD-034-R49), and the return names none.
- **Rejected: telling the answering session the paths and letting it say which apply.** A session that does not answer would
  need a hold, or the gap stays open.

## 5. What to watch

In critical-thinking-ai, merged returns whose `undeclared_writes` name `graphs/critical-thinking-evidence/`, once its key is
in and the answering repositories run a release that holds this: ten of thirteen before, wanted zero.
`docs/evidence/what_a_return_writes/replay.py` prints it. Its second count, pairs that waited for nothing, says when the
line costs more than it saves: past half of the pairs, narrow the key or drop it.
