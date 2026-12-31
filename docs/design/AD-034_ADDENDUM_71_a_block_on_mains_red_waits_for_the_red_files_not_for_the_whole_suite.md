# AD-034 ADDENDUM 71: a block on main's red waits for the red files, not for the whole suite

**Date:** 2026-12-31. **Status:** Accepted. Decided in the task that builds it, SEL-390
(`cc_tasks/2026-12-31_SEL-390_a_branch_blocked_on_main_s_red_is_re_gated_once_those_files_pass_on_main.md`), from factory's
OODA-681. The operator may override it afterwards.
**Amends:** AD-034-R42 (Amendment 71.1), as Amendments 38.1, 40.1 and 63.1 left it. No new ruling.
**Reads, does not amend:** AD-034-R26 (nothing merges without a gate that passed on the tip it merges); R39 (what ends the closure);
factory F-027 item 2 (red twice is a park).
**Code:** `seldon/core/gate_plan.py` (`reds_answered`, `_answers`, `_main_reds`, `r42_due`); `seldon/commands/dispatch_worktree.py`
(`regate_main_red`).
**Tests:** `tests/test_a_block_on_mains_red_is_regated_when_the_red_files_pass.py`.
**Evidence:** `docs/evidence/repaired_red_waits_for_green/replay.md`.

## 1. What was wrong

SEL-374 was finished. Its merge gate failed on one file, which was main's fault, at 2026-12-30T20:53Z. SEL-385 repaired that file on main 35
minutes later. The branch still waited five hours on, because the rule asked for a whole run on main with nothing red in it. Since merge
gates are bounded, only main's scheduled run gives one, and each such run was red on some other file.

## 2. Prior art

### External

- **Memon and others 2017** (`memon2017googletesting`, factory's held copy, as ADDENDUM 63 read it) read a test's move from FAILED to PASSED as
  a fix, test by test and not suite by suite. *Followed:* a red file is answered when that file passes on a later commit of main.
- **Ananthanarayanan and others 2019** (`ananthanarayanan2019green`, held copy, as ADDENDUM 38 read it) do not charge a change for a fault in its
  base. *Followed:* once the fault is out of the base, nothing is left for the change to wait for.
- saved receipt: 1eaecd184d2cce63

  By the lines the search printed, no row is about retrying a change after its base is repaired. The task's Network line is `none`, so
  nothing was fetched.

### Internal

- ADDENDUM 38: one re-gate, once main is green. *Followed*, except for what "green" asks of a block classed `main`.
- ADDENDUM 63: main's reds are read and answered file by file, for the branch that holds a repair. *Followed*, with the same reading, for the
  branches that wait for one. Its section 4 left the wait alone for lack of cases, and says a bounded gate does not show that the rest of
  main is green. That still holds: the closure stays, and the branch merges only on its own gate.
- ADDENDUM 15: a scoped record does not end a red main. *Kept.*
- saved receipt: 64192e9d3efc1730

## 3. The ruling, as amended

<a id="AD-034-R42-SEL-390"></a>Amendment 71.1, of AD-034-R42: A kept branch whose block is classed `main` is also due for its one re-gate, with no passing full gate on main and while R39's closure holds, when every test file its own gate failed on has been answered on main since the block, and main is recorded red on no test file. What main is recorded red on, and what answers a file, are as Amendment 63.1 states them: on a commit of main that holds the red's, a passing full gate, a base run that passed the file, or a landed branch whose gate began after the red and ran and passed it, read from the rows its runner wrote. A gate without those rows answers nothing, and a block or a red run that named no file waits for a passing full gate. The re-gate merges only on a gate it runs itself, and it is still the only one. Its record names, under `answered`, each file and the event that answered it. A block classed `flake` or `unshared` waits as before.

## 4. What follows from it

- **Both halves are needed.** The next gate also runs the files main is red on, so a re-gate while another red stands would spend the
  branch's only one on it. And a file that only another task's gate met red is on no record as main's red, so the block's own
  files are asked by name.
- **The closure is not ended by it.** Main's whole run is still due as it was, and still says when merges are open again.
- **What is missed.** A red is read from the time it was recorded. A whole run that began before a repair landed and was recorded after it
  makes the repaired file red again until the next whole run.
- **`flake` and `unshared` are left alone.** ADDENDUM 63 section 4 names what would settle them.

## 5. What to watch

**Hours from a `main` block to its re-gate by code, and how many of those re-gates are red again.**
`docs/evidence/repaired_red_waits_for_green/tools/replay.py` prints both. Before, under bounded gates: three blocks, none re-gated, the longest
waiting 5.4 h at 02:20Z. Under whole gates: median 0.8 h, 2 of 14 red again. Expected: the next pass after the last red file is answered, and red
again no more often than 1 in 7. If the first ten show three or more red again, read what each met: a red the record did not hold would
argue against this rule.
