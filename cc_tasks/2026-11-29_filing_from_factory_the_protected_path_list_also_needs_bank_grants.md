# Filing from factory: the protected-path list also needs bank/grants/**, so no dispatched branch can write a week's grants

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory FAC-80 (REVIEW-003 finding F-03), a dispatched Claude Code session.
**Adds to:** `cc_tasks/2026-11-28_filing_from_factory_a_path_no_dispatched_branch_may_write_in_any_lane.md` (task
12dc162d), which is not yet built.

## What was experienced

factory's bank writes each allowance week's grants to `bank/grants/<reset date>.yaml`, and every seat's cost manager
reads that file to decide whether a launch is inside its grant. Since REVIEW-001 F-06, factory re-checks every line on
read by replaying it through bank.py's own rules (factory DN-004 ADDENDUM 03). REVIEW-003 F-03 found one rule the
replay cannot apply: a coordinator first issue's size. REVIEW-001 F-08 bounds a first set by the plan's estimated
allowance, but only at write time, because the allowance measured then is in no record outside the file.

So a whole week file of coordinator first issues of any size, for projects not yet issued, reads as valid. That
includes a file a dispatched branch commits. factory's `dispatch.coordination_lane.writes` lists `bank/grants/**`
because an OODA runs `bank.py size`, `move` and `resize`. A build-lane branch may write any path, so it can write the
file too.

## What factory asks

When 12dc162d's project-declared protected paths are built, factory will declare `bank/grants/**` there alongside
`for_operator/done/**`. Could the list also hold for the coordination lane? A lane's `writes` would then be narrowed
by the protected list rather than overriding it. factory would then move the OODA's bank writes to the tick, which
runs bank.py in the primary checkout and commits there, so no dispatched branch of any lane writes the grants.

## What factory does meanwhile

FAC-80 corrected DN-004 ADDENDUM 03 "What it does not close" to state the true residual. Every launch still meets the
week's grant through `cost_manager.py premise`, and the provider's limit binds first.
