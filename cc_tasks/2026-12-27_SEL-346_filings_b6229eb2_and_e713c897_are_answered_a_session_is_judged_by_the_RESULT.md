# RESULT: SEL-346, a session is judged by the model that served its own turns

**Date:** 2026-12-27. **Outcome:** done, Parts A and B.

What decides the served model now: the session's own turns, not the largest token count. If any of them was served by a model other than the one asked for, the session is `model_substituted`. A subagent's model is listed and decides nothing.
The replay's two counts, over 3,067 kept launches: the old reading called 1 substituted, the new one 0. They differ on FAC-598's first launch and nowhere else, as predicted.

Recall used: seldon:AD-035-R6, seldon:LESSON-003

**Failure class:** model_substituted | seen before: first | cause: when no single `modelUsage` entry's output equals the envelope's own `usage`, `served_model` names the model with the most output tokens, and a subagent's tokens are in that count (record: seldon/models.py `served_model`; factory event 75070eb3) | change: removes the cause | sfv: none (a deterministic reader applied a rule that does not hold for this input)

## Part A: what changed

- **The reading.** `own_turn_models` in `seldon/models.py` reads the `assistant` records with no `parent_tool_use_id`. The
  dispatcher's `_model_receipt` passes them to `receipt`, and both places a worktree session is judged go through it.
- **One own turn on another model is a substitution.** The CLI's fallback is scoped to a turn, so a session can be swapped for one
  turn and come back. The old rule passed that; none is in the kept logs.
- **`<synthetic>` is no swap.** It is the only name on own turns that is not a model: 60 messages in 59 of 3,123 launches, written by
  the CLI for a usage limit, a lost network or an expired sign-in.
- **A call held only as an envelope reads as before,** and `served_model`'s docstring says when that is right.
- **The decision:** AD-035 ADDENDUM 04 amends R6, with its register record.

**Not shown by the replay:** that a real swap is caught. No kept launch holds one, so that rests on the tests.

**The published stream format was not read.** The task asks for it, but its `Network` header is `none` and the gate refused the
fetches. I read the descriptions the CLI carries in its own binary instead; they say a subagent's messages carry
`parent_tool_use_id`. Quotes are in `docs/evidence/served_model_of_a_session/replay.md`.

## Part B

`CLAUDE.md` now says the consumers are the rows of factory's `registry.md`. The sentence on `desktop_commit.paths` stays.

## Squiddy's copy

Squiddy was not changed. The call built in `model_client.py` (line 548) passes `--tools ""`, so it has no tool to start a subagent
with and cannot meet this case. I read that one call site, not every caller in squiddy.

## Tests

- `tests/test_a_session_is_judged_by_its_own_model.py`: 13 tests. 5 failed before the change; the other 8 hold what must not change.
- 132 tests in 9 files pass: that file, `test_models.py`, the dispatcher's receipt, transcript and usage-limit tests, the paper
  audit, and three that read `CLAUDE.md`'s text or length.
- The whole suite was not run; the merge gate selects for this change.

**The number to watch:** `dispatch_finished` records with `failure: model_substituted` whose log holds no own turn by another model.
Expected: zero, in each repository once its pass runs a release that holds this.

**Files outside Touches:** none.

## For factory

**Nothing to build:** a task may now ask its subagents to run on any model, however much they write; the finish lists those models in
`side_models`. This holds in a repository once its pass runs a seldon release that holds SEL-346. The session itself must still be
served by the model its `Model` header names, in every turn. `CLAUDE.md`'s consumer list now points at your `registry.md`.
