# AD-034 ADDENDUM 63: a branch that repairs main's red does not wait for a green main

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-339
(`cc_tasks/2026-12-27_SEL-339_filing_573449b0_is_answered_a_kept_branch_that_repairs_main_s_red_does.md`), from factory's filing
`573449b0`. The operator may override it afterwards.
**Amends:** AD-034-R42 (Amendment 63.1), as Amendments 38.1 and 40.1 left it; AD-034-R38 (63.2), as 53.1 left it. No new ruling.
**Reads, does not amend:** AD-034-R26 (nothing merges without a gate that passed on the tip it merges); R39 as amended by 51.4 and
53.2 (what ends the closure); factory F-027 item 2 (red twice is a park).
**Code:** `seldon/core/gate_plan.py` (`repairs`, `main_reds`, `files_passed`, `r42_due`, `repair_landed`, `scheduled_due`);
`seldon/commands/dispatch_worktree.py` (`regate_main_red`).
**Tests:** `tests/test_a_branch_that_repairs_main_is_regated_without_a_green_main.py`.
**Evidence:** `docs/evidence/repair_waits_for_green/replay.md`.

## 1. What was wrong

On 2026-12-24 seldon's main was red on one test file. SEL-292 held the repair, and its own gate ran that file green. Another file
flaked, so it was blocked. R42 re-gates such a block once main is green, and main could not be green until SEL-292 landed. A
check-in broke the circle by hand. The replay finds that circle once in 29 blocks.

Beside it, a block whose kept worktree was gone was passed over on every pass and nothing said so.

## 2. Prior art

### External

- **Ananthanarayanan and others 2019** (`ananthanarayanan2019green`, factory's held copy, section 2.2), of batches: "a second change
  that fixes an issue of the first change must be included in the same batch in order for the first change to pass all its tests.
  Otherwise, the first patch will never succeed." *Followed:* a queue that holds the fix back until the thing it fixes is green never
  moves. The first change is already on main here, so the fix is tested on top of it and goes in.
- **Memon and others 2017** (`memon2017googletesting`, held copy) read a test's move from PASSED to FAILED as a breakage and from FAILED
  to PASSED as a fix, and only where no other outcome lies between do "we know for sure the culprit". *Followed:* a repair is read as
  that second move, FAILED on a commit of main and PASSED on a tree that holds it, with nothing on main in between having answered.
- saved receipt: 384f2ca8dd44d4f8

  By the lines the search printed, no row is about a change that repairs a broken main line.

### Internal

- ADDENDUM 38: main's red is not the branch's, and one re-gate. *Followed.* Its wait for a green main is what this departs from, in
  one case.
- ADDENDUM 40: the two alone runs, whose base run is the record that main is red on a file. *Followed.*
- ADDENDA 51 and 53: bounded gates; main's run beside the queue, due at once after a merge under closure. *Followed.*
- saved receipt: dee14fffde592c74

## 3. The rulings, as amended

<a id="AD-034-R42-SEL-339"></a>Amendment 63.1, of AD-034-R42: A kept branch that holds the repair of main's red gets its one re-gate at the next pass, with no green main. It holds the repair when main is recorded red on one or more test files and, for every one of them, the gate that blocked the branch ran the file and it passed, on a tree that holds a commit the file was red on, in a gate that began after that red was recorded. Main is recorded red on a file by the base run of a block's two alone runs, or by the red scheduled run that holds R39's closure, until something later on main answers it: a passing full gate, a base run that passed the file, or a landed branch whose gate ran and passed it. That a gate ran a file is read from the row its runner wrote for each test, whose digest the gate's record holds, and never from the file's absence among the failures; without those rows the block waits as before. The block's class must be `main`, `unshared` or `flake`. The re-gate merges only on a gate it runs itself, it is still the only one, and its record names the files under `repairs`. Of two branches that hold one repair, the second is judged after the first has landed or failed. A block of these classes whose re-gate can never come, since its kept worktree is gone or main no longer holds its base, gets one `dispatch_main_red_regated` record with `refused` and the reason, and waits for a person.

<a id="AD-034-R38-SEL-339"></a>Amendment 63.2, of AD-034-R38: Main's whole run is also due at once, on any pass, when a branch re-gated as a repair has landed and no whole run has covered the landing.

## 4. What follows from it

- **Every red file, not one of them.** The re-gate runs all of main's red files. A branch that repairs one of two would spend its only
  re-gate on a red already on record.
- **After the red, not before it.** The red of 2026-12-24 came from squiddy's checkout, not from a commit of seldon. A gate that
  passed the file before that change says nothing of the repair.
- **What is missed.** A repair whose gate ran before main's red was recorded waits, as it did. So do two branches that each repair one of
  two red files, and any project whose gate is not a pytest call. Each needs a person, and main's own red is already told.
- **The closure is not ended by it.** A bounded gate that passed the red file does not show that the rest of main is green. Under a
  closure Amendment 53.2 already made main's run due at once after such a landing. Where the red was known only from a base run there is no
  closure, and the run could be a day away while the other blocks on that red waited for it; 63.2 makes the two cases alike.
- **A flake or an unshared red still waits for a full pass on main.** The green has become rarer: about one passing run a day. One
  such block has met it, and that block's main was red the whole time. That is too few to change the rule. What would settle it: ten
  `flake` or `unshared` blocks made under bounded gates while no closure held, the number on record from before. For each, compare the hours
  from the first landing on a passing gate to the full pass, and whether the re-gate was green (7 of 10 were).

## 5. What to watch

Hours from a `main`, `unshared` or `flake` block to its re-gate, and hand redrives of such blocks:
`docs/evidence/repair_waits_for_green/tools/replay.py` prints both. Before: median 1.3 h and six redrives in 28 blocks under whole gates; 5.6 h and
none in one block under bounded gates. Expected: for a block with `repairs`, the next pass (minutes) and no redrive; for the rest, no
change from this addendum.
