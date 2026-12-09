# The migration so far: seams 1 to 5, and where the suite now looks like ending

**For:** the operator. **Date:** 2026-12-08. **By:** SEL-196 Part A. **Sources:** the RESULTs of SEL-184, SEL-187,
SEL-192, SEL-193 and SEL-195; SEL-188R's `end_state.md` and `data/all.json`; SEL-186's gate JUnit (the newest
whole-suite run). The re-estimate is `tools/migration_estimate.py`, and its output is `migration_estimate.txt`.

## In one paragraph

Five seams have landed. Together they saved about 1,500 to 3,300 test-seconds, almost all of it from the first seam.
That is about 4 to 10 minutes of the gate's wall time, and most of it was already in the 29.5 minutes measured after
seam 1. **The whole suite is now about 27 to 29 minutes**, estimated, not measured: no whole-suite run has happened
since SEL-186. The two rule seams so far each kept three of their four whole-pass tests. At that rate, **the suite ends
near 22 minutes (17 to 26), not 15 to 25.** The 15-minute end is out of reach unless far more whole-pass tests turn
out to be retirable than seams 4 and 5 found.

## Seams 1 to 5: predicted against measured

| seam | kind | plan predicted, test-s | measured or estimated, test-s | whole-pass tests retired / kept |
|---|---|---:|---:|---|
| 1, SEL-184: the controls' probe gets a stand-in | port | 1,500 to 3,200 | 1,214 to 2,496 | none decided (a port seam) |
| 2, SEL-187: scaffold projects copied from a template | port | 1,700 to 1,900 | 240 to 750 | none decided |
| 3, SEL-192: the tree read once per pass | port | at least 7 % of five files (about 82) | 44 (39 to 58) | none decided |
| 4, SEL-193: launch planning | rule | 99 to 180 | about 25 | 1 retired, 3 kept |
| 5, SEL-195: the merge decision | rule | 150 to 220 | about 16 | 1 retired, 3 kept |
| **1 to 5** | | **3,531 to 5,582** | **about 1,534 to 3,345** | **2 retired, 6 kept** |

- Every seam came in under its plan's prediction. Seam 1 came closest. Seam 2 missed most, because the plan counted
  1,560 tests and only 511 build a scaffold project.
- The two rule seams together saved 41 s against a predicted 249 to 400 s. Each rule seam's saving is almost
  entirely the whole-pass tests it retires. Moving rule claims into in-process tests costs nothing but saves almost
  nothing, because those claims were already cheap.
- The measured column mixes terms. Seams 1 and 2 are whole-suite estimates, seam 3 is on its five files, and seams 4
  and 5 are in SEL-186's terms.

## The whole suite now

- **Measured, after seam 1:** 10,194 test-seconds, **29.5 minutes** of wall time (SEL-186's gate, 6 workers, an
  effective parallelism of 5.75).
- **Estimated now, after seams 2 to 5:** 9,345 to 9,874 test-seconds, **27.1 to 28.6 minutes**. That is 29.5 minutes
  less seams 2 to 5. It is an estimate because no whole-suite run has happened since SEL-186: every merge gate since
  then has run a budgeted share (SEL-186's 1,000 unit-seconds).
- Machine load moves these figures more than any seam. The same suite has measured 10,194 and 18,734 test-seconds on
  different days.

## The gate for one rule change: now against the plan's 1 to 2 minutes

SEL-188R's target is a median of 367 to 734 test-seconds, **1 to 2 minutes**, for a change to one rule function at the
end of the migration.

- **Now: about 2.8 minutes at the median** (976 s, SEL-188R's computed figure). Seams 4 and 5 took 42 s out of two
  files, which does not move a median over 438 functions.
- **It varies widely by stage:**
  - a change to `plan_launches` (seam 4) selects about 5.0 minutes;
  - a change to the merge rule (seam 5) about 12.9 minutes;
  - a change to the gate record's step (this seam, before it) 0.4 minutes, already under the target.
  - Rules that every pass runs select every whole-pass test. That is structural, and no rule seam removes it.
- **None of this is what the merge gate actually runs.** The gate is capped by SEL-186's 1,000 unit-seconds and
  defers the rest to the scheduled run on main.
- **At the end, re-estimated:** about 640 s (1.9 minutes) at the median, if a quarter of the two-claim tests are
  retired as seams 4 and 5 found. That is SEL-188R's 734 s (all kept) less a quarter of the gap to 367 s (all retired).
  The plan's 1 to 2 minutes holds only at its upper end.

## Where the suite ends after all 20 seams, re-estimated

The re-estimate keeps SEL-188R's model (`tools/size.py`) and replaces three of its inputs with what was measured:
1. **Seam 2 is 240 to 750 test-s in total**, not 1.09 to 1.22 s off every staying test.
2. **Seam 3's 39 to 58 test-s is counted.**
3. **A two-claim test gives up its pass a quarter of the time.** Seams 4 and 5 decided 8 two-claim tests and retired
   2. With so few, the 95 % interval on that share is 7 % to 59 % (Wilson).

It adds one correction:

4. **Some "moves" tests may be hidden carriers.** SEL-195 found that a whole-pass test SEL-188R classed "moves" can
   be the only carrier of a wiring claim. Of seam 5's two such tests, one stayed. The worst case keeps half the
   seconds of the "moves" tests over 0.5 s.

| case | test-s | wall, minutes |
|---|---:|---:|
| SEL-188R's "every two-claim test kept", re-based | 8,406 | 24.4 |
| **central: a quarter of two-claim tests retired** | **7,489** | **21.7** |
| best: 59 % retired, seams 2 and 3 at their high end | 5,974 | 17.3 |
| worst: 7 % retired, seams 2 and 3 at their low end, half of the big "moves" seconds stay | 9,031 | 26.2 |
| SEL-188R's "every two-claim test retired", re-based | 4,737 | 13.7 |

What is left out:
- **Port seam 8.** It is not sized here, and SEL-188R did not size it either. It can only lower these figures.
- **New tests entering through the scaffold.** These raise every row. In December, 49 % of new test files imported
  the scaffold (SEL-183).

**Does the plan's 15 to 25 minutes still stand? No, not as written.** Given the retirement rate seen so far, the
honest range is **17 to 26 minutes, most likely about 22**.
- The low end of 15 needs about three-quarters of the 340 two-claim tests to give up their pass. Seams 4 and 5 gave up
  one in four.
- The high end can pass 25 if many "moves" tests turn out to be the only carriers of their wiring, as one did in
  seam 5.
- **The non-scaffold tests set a floor no seam touches:** 3,013 test-seconds, about 8.7 minutes.
- Each further rule seam tightens the retirement share. This seam adds four decisions to the eight so far.
