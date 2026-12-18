# SEL-265: seldon returns to one lane by SEL-181-OPT-IN's return rule

**Written:** 2026-12-18, by the SEL-265 session. **Record:** `seldon:SEL-265-RETURN`, accepted, anchored at AD-037-R9
(where register record 00554 `seldon:SEL-181-OPT-IN` is), scope `[seldon]`. **Source:** SEL-263's ruling on factory's
filing `b612fe82`, `docs/evidence/filing_rulings_2026_12_18/rulings.md`, "Filing 2", lines 93 to 94.
**Prior art:** a pre-registered stopping rule is applied as written once its condition is met (Nosek, Ebersole,
DeHaven and Mellor, "The preregistration revolution", PNAS 2018).

## The reading

`seldon dispatch status` in seldon's primary checkout at 2026-12-16T05:01:38Z (factory FAC-349; the filing's §1),
over 2026-12-09T05:01Z to 2026-12-16T05:01Z, wholly after the opt-in of 2026-12-08:
last 7 days: 74 launch(es), wait median 2.1 h, p80 20.7 h, 12 over 24 h; 80 merged, 12 merge-blocked (13% of
finishes). SEL-263 reproduced the 80 and the 12 from seldon's event store (`blocks.txt` beside the rulings).

## The rule applied

Record 00554: "a merge-blocked share of finishes above 8 of 107 (0.0748) returns seldon to max_parallel: 1".
12 of 92 is 0.130, above 0.0748. SEL-263 ruled that the rule applies as written, and also found the record's other
term broken (SEL-179 sensor (a): 26 of 52 overlapping launch pairs both code-changing). `seldon.yaml`
`dispatch.max_parallel` is 1 from this task's merge.

## Why the record states the reading

AD-037-R9 as amended (ADDENDUM 10) asks that the same reading be recorded beside the baseline after seven days at
two. `qc.parallel_readings` reads every accepted record anchored at AD-037-R9 that names a repository, and
`qc.parallel_findings` names one that states no baseline as `seldon dispatch status` prints it, whatever the
project's `max_parallel`. So this record states the reading in that form: it is the comparison record R9 asks for,
and it is the record of the return.

## What it does not do

It does not withdraw AD-037-R9 and does not edit 00554. A new opt-in is a new record, anchored at AD-037-R9, with a
new baseline taken on the scoped-gate regime (SEL-263's rulings, "For a new opt-in").

## The decision

Seldon returns to dispatch.max_parallel: 1 on 2026-12-18 by seldon:SEL-181-OPT-IN's return rule. Its reading after 7 days at two, from seldon dispatch status at 2026-12-16T05:01:38Z (factory FAC-349, filing b612fe82): last 7 days: 74 launch(es), wait median 2.1 h, p80 20.7 h, 12 over 24 h; 80 merged, 12 merge-blocked (13% of finishes). 12 merge-blocked of 92 finishes (0.130) is above the rule's 8 of 107 (0.0748), and SEL-263 ruled that the rule applies as written (docs/evidence/filing_rulings_2026_12_18/rulings.md, Filing 2). AD-037-R9 is not withdrawn and SEL-181-OPT-IN is not edited; a new opt-in for seldon is a new record anchored at AD-037-R9 with a new baseline.
