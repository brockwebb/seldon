# SEL-181: seldon opts into two lanes under AD-037-R9 as amended

**Written:** 2026-12-08, by the SEL-181 session (task 09bb55c1). **Record:** `seldon:SEL-181-OPT-IN`, accepted,
anchored at AD-037-R9, scope `[seldon]`. **Form:** factory F-061 as amended by its register record 00095 (the
statement quotes the baseline line as `seldon dispatch status` prints it, so `qc.parse_baseline_words` reads it).
**Pre-registration:** `docs/evidence/sel179/prediction.md` (SEL-179), unedited.

## The baseline

`seldon dispatch status` at 2026-12-08T05:59Z, `docs/evidence/sel181/dispatch_status_2026-12-08T0559Z.txt` line 7:
last 7 days: 110 launch(es), wait median 7.5 h, p80 10.7 h, 3 over 24 h; 99 merged, 8 merge-blocked (7% of finishes).
The merge-blocked share is 8 of 107 finishes, 0.0748.

## The source

The operator, 2026-12-07 10:24 EST, quoted by SEL-179's task file: "run your recommendations in parallel SEL-177 and
SEL-178R". The recommendation he answered (FCT-18): one read-only lane beside the fix lane, for work that changes no
code. His standing word that work changing code runs one task at a time (2026-12-06 20:36 EST) is kept.

## The decision

Seldon opts into parallel dispatch under seldon AD-037-R9 as amended (ADDENDUM 10) and sets dispatch.max_parallel: 2. Its baseline, from seldon dispatch status at 2026-12-08T05:59Z: last 7 days: 110 launch(es), wait median 7.5 h, p80 10.7 h, 3 over 24 h; 99 merged, 8 merge-blocked (7% of finishes). The second slot is for tasks that change no code, whose Touches name only docs/evidence/** or docs/design/**, and for nothing else until the operator says otherwise; two tasks that change code are never run at once, kept apart by Exclusive, Touches and the writes edge as AD-034 has them (R1, R45 to R48). After 7 days at two the same reading is recorded beside the baseline; a merge-blocked share of finishes above 8 of 107 (0.0748) returns seldon to max_parallel: 1. SEL-179's prediction (docs/evidence/sel179/prediction.md) is refuted, and seldon returns to max_parallel: 1 the same way, if over the first ten launches at two any pair of code-changing tasks runs at once, any red merge gate is attributable to load, or four or more of those gates are red. The source is the operator's words of 2026-12-07 10:24 EST quoted by SEL-179: "run your recommendations in parallel SEL-177 and SEL-178R". Seldon only is named; no other repository is opted in by it.

## How the second slot is kept to work that changes no code

The dispatcher does not read a task's `Touches` to decide which slot it takes (SEL-181 stop condition 1: no change to
launch planning). A code-changing task is kept from running beside another code-changing task by the headers AD-034
already reads: `Exclusive: yes` runs alone (absent means yes, AD-034-R1); a declared `Touches` defers an overlapping
declared candidate; the `writes` edge defers a candidate whose measured write set overlaps one in flight (R48).
Sensor (a) of `docs/evidence/sel179/sensors.py` counts any pair of code-changing tasks that ran at once.
