# SEL-382: two weeks of searches that also read factory, seldon and squiddy are read, on 14 January

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-30. **Authored by:** factory OODA-673 (the coordinator's check-in; F-044, DN-003), change 2, so that the reading SEL-370 promised is scheduled.
**Governing:** AD-031 ADDENDUM 03 (AD-031-R9: which repositories the search reads); SEL-370's RESULT, "The number to watch".
**Prior art:** internal: SEL-370 (`docs/evidence/recall_repositories/`: the count before, the replay and their tools); SEL-311 and SEL-372 (dated readings). External: none, a reading.
**Failure class:** none (a dated reading)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 150k tokens. A reading, not a stop. Basis: SEL-372, a dated reading of the same size, was filed at 150k.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/recall_repositories/two_weeks.md
**Premises:**
- premise: two weeks have passed since SEL-370 merged (2027-01-14 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20270114" | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

Since SEL-370 merged on 2026-12-30, the search a task gets at registration also reads factory's, seldon's and squiddy's records. It costs a small project about 20 seconds of processor time where it cost about 3. Before it, 9 of 1,004 `Recall used:` records named another repository's record, and none did in icsp_notebook, critical-thinking-ai or factory. SEL-370 said: read it again after two weeks, and if those three are still at 0, cut the list.

## Part A: the reading

1. Find when each project first searched with the longer list. A project's dispatcher runs its own seldon release, so this can be later than the merge; squiddy and arnold also wait on the filings SEL-370 sent them. The window starts there. Where it is shorter than two weeks, give what there is and say so.
2. Count with `docs/evidence/recall_repositories/watch.py <from>`, per project, beside `watch_before.md`.
3. Read each record that names another repository's: did the hit change the work, or was it only listed?
4. Write `docs/evidence/recall_repositories/two_weeks.md`: both counts side by side, what the cases show, and one conclusion: keep the list, cut it, or too few records to say. A project that registered few tasks in the window is weak evidence, not a zero.

Do not change `seldon.yaml` here. If the reading says cut, name the change in the RESULT for the check-in to file.

Acceptance:
- `check: test -s docs/evidence/recall_repositories/two_weeks.md` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
