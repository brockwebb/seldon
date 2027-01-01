# SEL-311: seldon's first week at two lanes, beside its baseline

**Two lanes passed the bar: 5 of 118 finishes were blocked at the merge (4.2%), against 9 of 47 (19.1%) at one lane.**
**One of the five blocks came from the second lane.** Two tasks changed the same test file, and one had not declared it.
**The rule that two code tasks never run at once did not hold.** 11 of 35 overlapping pairs broke it. None of those pairings caused a block.
**The cause is the same for both:** the dispatcher trusts the files a task declares, and some tasks change others.
**The count stays at two.**

**Written:** 2027-01-01, by the SEL-311 session. **Record:** `seldon:SEL-311-WEEK-ONE`. All numbers are measured.

## Beside the baseline

| | One lane (to 2026-12-25T19:20Z) | Two lanes (to 2027-01-01T05:05Z) |
|---|---|---|
| Launches | 40 | 115 |
| Merged | 38 | 113 |
| Merge-blocked | 9 (0.1915) | 5 (0.0424) |
| Wait, median / p80 | 2.3 h / 10.1 h | 4.2 h / 15.6 h |
| Waited over 24 h | 0 | 15 |

- Baseline line: last 7 days: 40 launch(es), wait median 2.3 h, p80 10.1 h, 0 over 24 h; 38 merged, 9 merge-blocked (19% of finishes).
- New line: last 7 days: 115 launch(es), wait median 4.2 h, p80 15.6 h, 15 over 24 h; 113 merged, 5 merge-blocked (4% of finishes).
- **The window is not all two-lane.** SEL-309 merged at 2026-12-25T20:38Z, so 152.5 of the 168 hours ran at two. Over those alone:
  104 merged, 5 blocked (0.0459).
- **Two tasks were running for 16.6 of those hours**, one for 44.0, none for 91.8 (`code_pairs.txt`).
- **The lower share is not evidence that two lanes block less.** The whole-suite merge gates behind all 9 baseline blocks had
  ended on 2026-12-24. The fairer bar is the 11 merges after them, which had no block.
- **Waits got longer.** This reading does not say why.

## The five blocks

| Finish (UTC) | Cause | Did the other lane have a part? |
|---|---|---|
| 12-26 08:54, SEL-314 | All 59 tests passed; pytest then could not remove its scratch folder, because a test's supervisor was still running. SEL-321 fixed it. | No. No other seldon task ran. Machine load was 154. |
| 12-30 20:53, SEL-374 | Main was red on `test_sel063_part_a.py`: SEL-370 made an argument required and missed one test. SEL-385 fixed it. | No. SEL-381 ran beside it until 20:32, but the red was SEL-370's. |
| 12-31 01:01, SEL-387 | Rebase conflict in the SEL-290 test file. SEL-383 had changed it and merged at 00:39. | **Yes.** They overlapped 00:22 to 00:39. SEL-387 declared that file; SEL-383 did not. |
| 12-31 01:05, SEL-384 | Main was red on `test_moving.py`: SEL-386 added a query column and missed one test. SEL-388 fixed it. | No. SEL-386 had merged before this task launched. |
| 12-31 01:43, REVIEW-031 | The same red as SEL-384. | No. |

So three came from two reds on main. All five tasks' work has since merged (SEL-387's as SEL-387R).

## Two code tasks at once

- **35 pairs overlapped. In 11, both tasks changed files under `seldon/`.** In 21 one did, in 3 neither.
- **One of the 11 came before SEL-310** put the rule in the planner (REVIEW-020 with SEL-303). The other ten came after it.
- **Nine of the 11 had a review on one side.** A review declares only its own folder, but its Part B fixes what is urgent, in code.
- **The other two had SEL-381,** which changed comments in `seldon/core/gate_budget.py` and declared no path under `seldon/`.
- **In six of the 11 both tasks changed `seldon/commands/dispatch_worktree.py`.** Each still merged.
- **It is wider than these pairs:** 40 of the 104 merges changed a file under `seldon/` that they had not declared. 32 of them had declared
  another path there, which is enough for the rule to hold; 8 had declared none.
- SEL-179's tool counts 26 such pairs, because it counts anything outside `docs/evidence/` and `docs/design/` as code.
  `code_pairs.py` reads what each merge changed.

## Where each number comes from

- `dispatch_status_2027-01-01T0505Z.txt`: the status output, whole. Line 10 is the reading.
- `blocks_2026-12-25_to_2027-01-01.txt`: SEL-263's `blocks.py`, the same seven days.
- `sensors_2026-12-25_to_2027-01-01.md`, `sensors_since_two_lanes.md`: SEL-179's `sensors.py`, seven days and since the merge.
- `code_pairs.py`, `code_pairs.txt`: the pairs, since the merge.

## The decision

On 2027-01-01 seldon's first week at two lanes is read beside the baseline of seldon:SEL-309-OPT-IN, which stands and is not superseded (AD-037-R9 as amended by ADDENDUM 10). The reading, from seldon dispatch status at 2027-01-01T05:05Z: last 7 days: 115 launch(es), wait median 4.2 h, p80 15.6 h, 15 over 24 h; 113 merged, 5 merge-blocked (4% of finishes). The merge-blocked share is 5 of 118 (0.0424), below the bar of 9 of 47 (0.1915); 152.5 of the 168 hours ran after SEL-309 merged, and over those alone it is 5 of 109 (0.0459). One of the five blocks came from the other lane: SEL-387's rebase conflict with SEL-383, which had changed a test file its Touches did not name. In 11 of 35 overlapping pairs both tasks changed files under seldon/, in every one because a task changed code there while its Touches named none, so nothing that reads Touches could hold them apart (10 of them since SEL-310 put dispatch.one_at_a_time, AD-034-R75, in the planner); in none did the pairing cause a block. dispatch.max_parallel stays 2. Seldon only is named.
