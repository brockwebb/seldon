# RESULT: SEL-398, squiddy's search now reads factory, and seldon needs no change

- **Squiddy's answer holds on its main branch.** I ran its three searches again and got the same records.
- **Its settings are still a copy**, though this task's title says they are not. Squiddy tried the reference and kept the copy.
- **Reading factory cost one search a record its task had used.** I added that to the reading due on 14 January (SEL-382).

Recall used: squiddy:2027-01-01_SQ-329_filing_5c51681c_is_answered_the_search_a_new_task_gets_also_reads_factory_RESULT
**Addenda to the task:** none. **Parts:** A done. **Date:** 2027-01-01.

## What was applied

No code or setting in seldon changed: the answer reports what squiddy did with seldon's change. Each claim was checked:
`docs/evidence/sel398/check.md`. The commit is on squiddy's main as `03797f4d`.

No squiddy task has been registered since, so this rests on replays, not on a real registration.

## What was not applied

- **Squiddy's move to the reference.** The copy matches seldon's settings today except for `selection` and `audit`, which it lacks. It can fall
  behind again. Squiddy's RESULT leaves that choice to the check-in.
- **The limit of eight records stays.** One loss in three searches chosen to show losses is no basis for changing it.
  SEL-370's replay of 20 squiddy tasks lost none of the five used records.

## Filed

- **SEL-382 ADDENDUM 02** (`fa74cc4e`, on main). It gives the start of squiddy's window, says the settings are a copy, and asks the reading to count used
  records that went out. SEL-382's own count shows only what was named, so it could not see such a loss.

## Checks

- No test was run, because no code changed.

**Outside Touches:** this RESULT, and the addendum above.

**AI use:** a Claude session wrote this. No person has reviewed it.
