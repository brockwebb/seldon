# SEL-232 replay: the merge gate notice and the `ungated` refusal over ai-readiness-kg's record

Run 2026-12-12 from this branch's code. Read-only: nothing in ai-readiness-kg was written.

- Tool: `tools/replay.py` (output `replay.jsonl`, kept beside this file). Run as
  `PYTHONPATH=. python docs/evidence/no_merge_gate_notice/tools/replay.py <ai-readiness-kg primary checkout>`.
- Inputs: ai-readiness-kg's `seldon_events.jsonl`. Each task file is read by `git show` at the commit its registration
  read. That is `source_commit` when the registration recorded one, else the file's last commit at or before the
  `artifact_created` timestamp. `seldon.yaml` is read on `main` and on AR-009's kept branch
  `worktree-virtual-zooming-harp`.
- The functions called are the ones this branch adds: `dispatch_worktree.merge_gate_notice` and
  `dispatch_worktree.ungated_why`. Each block is read with `enabled: true`, as it stood at every launch; the stop file,
  not `enabled`, held the repository between launches.
- The two blocks. On main: `gate_command` none, `gate_record` none, `enabled` true. On AR-009's branch: `gate_command:
  bash scripts/seed_worktree_from_primary.sh && make gate-task`.

## Hypothesis 1: the notice at registration

Predicted (the task file): AR-005, AR-006, AR-007 and AR-009 print the notice against main's block (4 of 4). AR-004,
AR-008 and AR-010, "which each have a pytest check", print none (0 of 3). The four against AR-009's branch block print
none (0 of 4). Refuted if any count differs.

| Task | Registered (UTC) | File read at | Checks in it | Predicted, main | Actual, main | Predicted, branch | Actual, branch |
|---|---|---|---|---|---|---|---|
| AR-004 | 2026-12-02T22:07:05Z | `5e408ae6` (source_commit) | 4, one `python -m pytest` | none | none | | |
| AR-005 | 2026-12-10T17:41:03Z | `42db21b7` | none | notice | notice | none | none |
| AR-006 | 2026-12-10T20:37:14Z | `607da569` | none | notice | notice | none | none |
| AR-007 | 2026-12-11T14:22:11Z | `dce3eb92` | none | notice | notice | none | none |
| AR-008 | 2026-12-11T15:10:17Z | `3c4a8423` | **none** | none | **notice** | | |
| AR-009 | 2026-12-11T15:21:15Z | `7bb2a7c4` | 3: `grep -q`, `test -f`, `test -f` | notice | notice | none | none |
| AR-010 | 2026-12-11T18:42:13Z | `b670a24c` | 6, one `python -m pytest` | none | none | | |

Counts, predicted beside actual:

- The class against main's block: predicted 4 of 4, actual **4 of 4**. Held.
- The three beside it against main's block: predicted 0 of 3, actual **1 of 3**. **Differs.**
- The class against the branch's block: predicted 0 of 4, actual **0 of 4**. Held.

### The count that differs: AR-008

The task's step 4 says "If a count differs from the prediction, stop and say so." This count differs. This section
says what it is, and the RESULT says what was done about it.

AR-008's Desktop thread committed the file three times. Its registration read the first commit. The `check:` lines
came in afterwards (`git log` on the file in ai-readiness-kg; the rows are `"1-versions"` in `replay.jsonl`):

| Commit | Committed | Checks | Notice against main |
|---|---|---|---|
| `3c4a8423` | 2026-12-11T15:10:14Z, 3 s before the registration (15:10:17Z) | none | notice |
| `a5a1c723` | 15:10:38Z, 21 s after it | none | notice |
| `5b0c14c0` | 15:20:40Z, 10 min after it | 5, one `/opt/anaconda3/bin/python -m pytest` | none |

AR-008's finish (store line 52395) recorded `checks_run: 5, checks_evidential: 1`. That is the third version, the file
its session ran. The prediction said AR-008 had a pytest check. That was true of the file the session ran and false of
the file as registered.

- **The prediction's mistake.** It described AR-008's file wrongly. It was not wrong about the notice.
- **Was the notice right?** Yes. At 15:10:17Z, AR-008 launched as registered would have finished with no evidence
  check and been blocked `ungated`, as AR-005, AR-006 and AR-007 were. The notice would have said so, and asked for
  what the author did ten minutes later: a check that begins with `pytest`.
- **On each file the session ran,** the count for the three is 0 of 3, as predicted (AR-004 `5e408ae6`, AR-008
  `5b0c14c0`, AR-010 `b670a24c`).
- **A consequence for the monitoring number.** A file edited after its registration is not read again for the notice.
  Registration records the notice once, on the task's `artifact_created`, and nothing records it again. This is how
  registration's other readings behave, and the dispatcher's c-criteria read the file at launch. So a notice can be on
  record for a task whose file later gains an evidence check. The task then merges, and it is not counted, because the
  number counts only `ungated` finishes. The reverse case would count. A file registered with a pytest check that
  later loses it would finish `ungated` with no notice on record, and AD-034-R67's number would count it.

## Hypothesis 2: the refusal says what ran

Predicted: with Part B's text, AR-009's recorded finish (`checks_run: 3, checks_evidential: 0`) reads as three checks
run, none of them merge evidence, and names `pytest`. AR-005's (`checks_run: 0`) reads as no check run. Refuted if
either text can be produced for the other finish.

| Finish | Store line | Stop gate | Text recorded at the time | Text now (`ungated_why`) |
|---|---|---|---|---|
| AR-005 | 51109 | 0 run, 0 evidential | no Stop gate check ran, no re-gate ran and no pass record is declared, and the project declares no `dispatch.gate_command` to run | no Stop gate check ran, no re-gate ran and no pass record is declared, and the project declares no `dispatch.gate_command` to run. What clears it: a check that begins with an evidence command (`pytest`; `dispatch.evidence_commands`), or `dispatch.gate_command` declared on main |
| AR-009 | 52840 | 3 run, 0 evidential | no Stop gate check ran, no re-gate ran and no pass record is declared, and the project declares no `dispatch.gate_command` to run | the Stop gate ran 3 check(s) and none begins with an evidence command (`pytest`; `dispatch.evidence_commands`), so none is merge evidence; no re-gate ran and no pass record is declared, and the project declares no `dispatch.gate_command` to run. What clears it: a check that begins with an evidence command (`pytest`; `dispatch.evidence_commands`), or `dispatch.gate_command` declared on main |

Predicted beside actual: AR-009 reads as three checks run, none of them evidence, and names `pytest`. **Held.**
AR-005 reads as no check run. **Held.** Neither text can be produced for the other finish. The text depends on
`checks_run` (0, or more than 0), and `tests/test_an_ungated_refusal_says_what_ran_and_what_clears_it.py`
(`test_the_two_texts_cannot_be_produced_for_each_other`) checks that. **Held.**

The hold's remedy for AR-009's block, as it would ring now (`held_remedy` with `merge_reason: ungated`, read from store
line 52840 by `finish_merge_reasons`):

> its merge was refused `ungated`: main declares no merge gate and its Stop gate ran no check that begins with an
> evidence command (`pytest`), so a redrive alone blocks the same way. Either declare `dispatch.gate_command` in main's
> seldon.yaml, then `seldon dispatch redrive 75f34da7`; or file a task that carries the kept branch with an evidence
> check (`check: pytest ...`) and let it land

The ring at the time (store line 52876) read "resolve what its merge_blocked Issue names in the kept worktree, then
`seldon dispatch redrive 75f34da7`".

## The monitoring number's baseline

`tools/monitor.py`, run over the eight registered stores on 2026-12-12 (`monitor_baseline.jsonl`):

| Store | `ungated` finishes | Without a recorded notice |
|---|---|---|
| ai-readiness-kg | 4 | 4 |
| factory (`.git/seldon/events.jsonl`) | 2 | 2 |
| critical-thinking-ai | 3 | 3 |
| seldon (`.git/seldon/events.jsonl`) | 0 | 0 |
| squiddy, hazbrief-mcp, aacps-ai-policy, arnold | 0 | 0 |

All nine finishes come before this change, so none of them could carry a notice. Nine matches the class register's
count in factory (`kind:merge_blocked:ungated`, nine instances in nine tasks). From the day this change lands, the
expected count of new `ungated` finishes without a recorded notice is zero (AD-034-R67).
