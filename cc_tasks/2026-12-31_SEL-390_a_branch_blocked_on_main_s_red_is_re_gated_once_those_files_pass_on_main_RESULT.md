# RESULT: SEL-390, a branch blocked on main's red is re-gated once the red files have passed on main

**The three branches that wait today will be taken by the next pass that runs this code.** SEL-374, SEL-384 and REVIEW-031 no longer need one whole run on
main with nothing red in it. A branch blocked on main's red is now also re-gated when both of these hold:

- every file its own gate failed on has passed on main since;
- main is recorded red on no file.

**What did not change:** the branch merges only on its own new gate, gets only one such re-gate, and `flake` and `unshared` blocks wait as before.

Recall used: factory:F-027, seldon:AD-034-R42, seldon:AD-034-R39
**Failure class:** kind:merge_blocked:regate_red | seen before: 103 (as filed) | cause: as filed; `r42_due` took only a passing whole run as the sign that main was repaired | change: removes the cause | sfv: none (a deterministic rule in code)
**Addenda to the task:** none. **Part A:** done. **Date:** 2026-12-31.

## What the replay shows

37 blocks in five stores, up to 2026-12-31T02:20Z (`docs/evidence/repaired_red_waits_for_green/replay.md`):

| | Before | Now |
|---|---|---|
| SEL-374, SEL-384, REVIEW-031 | not due | due 0.6 h, 0.8 h and 0.1 h after their blocks |
| The 15 older `main` blocks | all due | 11 the same, three sooner by seconds, one by 23 minutes |
| The 19 `flake` and `unshared` blocks | | none moves |

No re-gate would have come at a worse moment, as far as the record shows. The four older blocks that move were re-gated later on the same
repair and merged. The three new ones have not been re-gated yet, so how their gates end is a forecast.

I made OODA-681's table again. The moments for the three waiting blocks agree.

## What was read first

ADDENDA 38, 40 and 63 give no reason against this. ADDENDUM 63 warns that a bounded gate does not show the rest of main is green. That still
holds: main's closure stays until a whole run passes.

## What was built

- `gate_plan.reds_answered`, asked by `r42_due`. `main_reds` and it now share one reading of what answers a red file.
- The `dispatch_main_red_regated` record gets `answered`: each file and the event that answered it.
- Amendment 71.1 of AD-034-R42, in ADDENDUM 71 (71 was free), with its register record.

## Checks

- **Tests first:** the five that say "due" failed before the change and pass now. The file has 16 tests, one of them through the dispatcher.
- **The acceptance tests pass:** 16, 18 and 22, each file in its own process.
- **The other tests the gate selects for this change:** 346 tests in 16 files, with those of `red_alone`, all pass. Two more files that call the re-gate pass too (41 and 17), and the unused-import check.
- **The addendum's receipts:** both saved searches pass `seldon prior-art verify` (ledger event `d5b1dd5e`).
- **The whole suite was not run,** as the task says.

## Limits

- **A repair can be hidden for a while.** A whole run on main that began before a repair landed, and was recorded after it, makes the file
  count as red again until the next whole run. SEL-374 would have met this from 22:21Z to 23:31Z. It only makes a branch wait longer.
- **factory's check-in text is slightly behind.** `coordinator_tick.py` says seldon re-gates "once main is green". What it asks of the
  reader, not to redrive by hand, is still right. I changed nothing there.

**The number to watch:** hours from a `main` block to its re-gate, and how many of those are red again. Before: three blocks under bounded gates,
none re-gated, the longest waiting 5.4 h. `tools/replay.py` beside the evidence prints both. Nobody is assigned to read it.

I did not redrive the three waiting tasks.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
