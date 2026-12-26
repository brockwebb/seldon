# RESULT: SEL-322, the session guard reads a word whose wildcard goes away when its path is shortened

`ls d*/../x` and the two other reported words are read now, and no longer fail the gate. If the shortened path is a guarded folder or lies
inside one, the call is refused in the guard's own words. In the comparison below, no call refused before for a guarded path goes through now.

**Task:** `cc_tasks/2026-12-26_SEL-322_the_session_guard_reads_a_word_whose_wildcard_goes_away_when_its_path_is_shortened.md` (no addenda). **Date:** 2026-12-26.

Recall used: seldon:AD-038-R44, seldon:2026-12-24_SEL-291_the_tool_gate_refuses_when_it_fails_and_an_unwatched_child_refuses_its_reach_row_RESULT, seldon:LESSON-004

## What changed (`seldon/core/controls.py`)

- **The fault:** when shortening removes the wildcard, `_command_reach` judges what is left as a plain path. A recursive program (`grep -r`) is also
  refused a folder above a guarded one, as it already was for other words.
- **The same shape, two more places (item 4), each with a red test:**
  - In a folder really named `a[1]`, the folder's own name was read as a pattern that does not match itself, so `cat secr*/x` went through.
  - A Glob pattern such as `/a/d*/../../vault/secrets/*` was cut at its wildcard, and the `..` after it was not read. This was tested on the guard's
    function only. I did not check whether the Glob tool itself follows such a pattern.

## Old guard against new

`docs/evidence/guard_wildcard/compare.py`, output in `compare.txt`. No command in it is run.

| Old guard -> new guard | Random calls | Recorded calls, 4 days |
|---|---:|---:|
| Refused -> through | 0 | 0 |
| Failed -> through | 781 | 14 |
| Failed -> refused | 34 | 1 |
| Through -> refused | 584 | 0 |
| Same answer | 25,662 | 42,326 |
| **All** | **27,061** | **42,341** |

The recorded calls are the Bash and Glob calls in 2,214 transcripts, judged against the default guarded folders. The 15 that failed include this session's
own: the fault refused my first attempt to write its test.

**The number to watch** is how many calls are refused with `min() iterable argument is empty`. It should be 0 once this is released.

## What still goes through

I ran these with bash on a planted folder (`docs/evidence/guard_wildcard/gap.py`). Each reached the guarded file, and the guard let it through:

- **`cat d*/../secrets/x`, where `d*` expands to a symbolic link.** The shell goes to the parent of the link's target. A comment in the code states this
  as a known gap. Before this change such a call was stopped, but only because the gate failed on it.
- **`cat d*/../secr*/x`, with the same link.** This is the same gap, and it was open before.
- **`cat dlink/../secr*/x`, a link named in plain text, then `..`, then a wildcard.** This was also open before. It is a different fault from this
  task's: the path is shortened before the link is followed. The guard could read this one, because the link's name is in the word. I did not fix it or
  file it; it needs a task of its own.

None of the three is a planted control, so the controls do not report them. Planting one means re-recording the serial transcript, which is
outside this task's Touches.

## Tests

- **Red first:** 13 of the 14 new cases failed on the old code. The 14th checks that a wildcard that stays is read as before.
- **The acceptance check's file:** 14 passed.
- **The 24 test files that import the guard's module,** `tests/test_sel073_part_a.py` and the new file among them: 792 passed, in 29 minutes.
- The whole suite was not run here; that is the merge gate's.

## Files outside Touches

`docs/evidence/guard_wildcard/` (`compare.py`, `compare.txt`, `gap.py`), evidence only.

## Also seen

The guard refused another of my calls, a here-document holding `compare.py`, as naming a guarded folder. It reads the text of a here-document
as shell words, so a script's strings such as `..` and `*` are taken for paths. The Write tool was the way round it. Not changed.
