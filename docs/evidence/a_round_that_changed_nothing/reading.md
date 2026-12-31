# SEL-392 Part A: which refused Stop rounds changed nothing

**What was read.** The event stores of the 12 registered repositories that hold a `stop_gate` record, up to 2026-12-31T04:00Z.
`tools/replay.py` made the count; `replay.txt` is its output. Read only, no model call.

## What it says

1. **The new comparison would let four sessions go sooner than today's rule does.** It asks for the same failing rows and an unchanged tree.
   Two of the four ran to the CLI's cap. None of the four lost work by it.
2. **The red of the fourth, SEL-387R, was main's.** Letting it go is safe only if the merge round then gates the branch and classes the red.
   Today that does not always happen (point 3).
3. **Found on the way: a branch let go on a red scoped gate can merge without that gate being run again.** The pass's re-gate runs only the
   task's `check:` lines, and the merge takes them as its evidence. It happened six times. In the five factory cases the red was also met by
   another task's gate, and no later gate in the two days after the merge was red on that file. The sixth was a missing plugin.

## 1. The rounds

41 sessions have two or more consecutive refused rounds: 128 pairs of rounds.

| Failing rows | Commit unchanged, tree clean | Commit changed | Commit cannot be read |
|---|---:|---:|---:|
| the same | 41 | 18 | 63 |
| different | 1 | 3 | 2 |

- **The rows** are part, command and exit, and for the scoped gate the files that failed.
- **The commit** is the one in the round's `gate_run` record. 65 pairs, in 19 sessions, name no such record. 47 of them are PA-002 and
  ICSP-019, so this reading cannot say when the new rule would have ended those two.
- **No round whose commit is known had uncommitted files**, so asking for a clean tree costs nothing in this record.

**The task's count, made again:** 29 pairs have the same failed files in the gate and the same check outputs. 25 match under today's rule. With
pytest's counts masked 26 match, not 28. The two missing are SEL-387R's: the gate's row also holds the plan's own words (`budget: 16
file(s)`, then `17`), and the rule hashes them. So masking counts would not have ended SEL-387R.

## 2. The sessions the new comparison lets go sooner

Compared with today's rule and mask, replayed over the old rounds:

| Session | Let go at round | Today | What ended it in the record | Whose red |
|---|---:|---:|---|---|
| squiddy REVIEW-015-F1 | 3 | runs to the cap (10) | the cap; 22 minutes after round 3 | its own check, written wrong |
| squiddy SQ-318 | 3 | runs to the cap (10) | the cap; 2 minutes after round 3 | its own check, written wrong |
| factory OODA-518 | 3 | 4 | `no_progress`, one minute later | main's: another task's merge gate had met it |
| seldon SEL-387R | 3 | passed at round 4 | merged at 02:02Z | main's |

Three older sessions would also end sooner than they did, but today's mask already ends them at the same round or before: DIAG-028, OODA-423 and
REVIEW-002.

**Did any session repeat its failing rows on an unchanged tree and then pass?** Three did.

- **SEL-387R:** its only commit between was seven lines in its RESULT. It passed because the gate no longer chose the failing file.
- **OODA-423:** passed on the same commit at round 8. The red was main's, and its merge gate was red again on it.
- **REVIEW-002:** did commit more work and passed. Today's rule would let it go a round before the new one.

## 3. What happens to a session let go on main's red

- **REVIEW-031, the same red as SEL-387R's the same night:** let go at 01:38Z. The next pass re-gated it. The merge gate was red at 01:43Z and
  classed main's, AD-034-R42 re-gated it at 03:12Z, and it merged at 03:17Z. No person was needed.
- **DIAG-028:** the same path, merged 48 minutes after its session ended.
- **So SEL-387R would not have waited for a check-in.** It would have gone the way REVIEW-031 did.
- **Six branches skipped the gate instead:** OODA-518, OODA-526, OODA-530, FAC-670, OODA-606 and REVIEW-008. Nothing main changed met their
  files, so the merge took the re-run `check:` lines as evidence.
- **A task with no `check:` line is stuck.** The pass's re-gate records `no_checks`, and nothing asks again until its branch or main changes, when
  the answer is the same. No such case is in the record.

## 4. The number that would make a change not worth it

Written after the table above was seen and before anything was built. **One session, of those let go sooner than today's rule would, that
went on to change its own work and passed because of it.** One in four would be too many, because such work is lost to a redrive while the
gain is minutes. A second bar: no session gained at all.

**The reading: none of four, and four gained.** So the change is worth making. The gain is small: about 24 minutes of a squiddy slot, and
seven rounds in each of two sessions. The larger gain is that the finish reads `no_progress` where that is what happened.

## Limits

- Four sessions are few. The absence of a harmed one is weak evidence.
- Work outside the tree, such as a record in the event store, does not change the commit. A session making progress only there, in a check that
  still exits the same, would be let go. None is seen, but the 65 unread pairs could hold one.
- A row's recorded output hash was made by the mask of its day and cannot be made again. For old rounds "today's rule" is exact only for
  the gate's row.

**AI use:** a Claude session made this reading. No person has reviewed it.
