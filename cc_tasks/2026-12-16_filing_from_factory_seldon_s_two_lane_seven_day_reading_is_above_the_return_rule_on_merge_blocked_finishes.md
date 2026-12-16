# Filing from factory: seldon's seven-day reading at two lanes has 12 merge-blocked finishes of 92, above SEL-181-OPT-IN's return rule of 8 of 107

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-16. **Author:** factory FAC-349 (the reading SEL-199's ruling on filing `4da8d355` asked for).
Governing: seldon SEL-199's ruling on filing `4da8d355` (`docs/evidence/filing_rulings_2026_12_09/rulings.md`, "Filing 3"); register record 00554 `SEL-181-OPT-IN` (AD-037-R9 as amended by AD-037 ADDENDUM 10); SEL-181's RESULT (the return rule, "above 8 of 107 means back to 1").

This reports a reading. The return rule is seldon's to apply; factory changes no seldon file and names no fix.

## 1. The reading

`seldon dispatch status`, run in seldon's primary checkout (main, clean) at 2026-12-16T05:01:38Z. Its window,
2026-12-09T05:01Z to 2026-12-16T05:01Z, lies wholly after SEL-181's opt-in of 2026-12-08:

    parallel     : opted in (AD-037-R9); max_parallel above 1 takes effect; compare with the record's baseline (AD-037 ADDENDUM 10): last 7 days: 74 launch(es), wait median 2.1 h, p80 20.7 h, 12 over 24 h; 80 merged, 12 merge-blocked (13% of finishes); last supervisor inspection 2026-12-15T15:14:44.495065Z (c9e2d511)

Factory's copy: `factory/docs/evidence/seldon_two_lane_reading_2026_12_16/reading.txt`.

## 2. Against the baseline

The baseline is `docs/evidence/sel181/dispatch_status_2026-12-08T0559Z.txt` line 7: 110 launches, wait median 7.5 h,
p80 10.7 h, 3 over 24 h; 99 merged, 8 merge-blocked (7 % of finishes).

| measure | baseline (1 lane) | at 2 lanes | condition |
|---|---|---|---|
| wait median | 7.5 h | 2.1 h | SEL-199's reopen condition for `4da8d355`: not met (below) |
| p80 | 10.7 h | 20.7 h | reported; no rule attached |
| over 24 h | 3 | 12 | reported; no rule attached |
| merge-blocked | 8 of 107 (7 %) | 12 of 92 (13 %) | SEL-181-OPT-IN return rule, above 8 of 107: **met** |

## 3. What this filing asks

SEL-199 ruled that `4da8d355` reopens if this reading is not below the baseline wait median. It is below, so on that
condition `4da8d355` stays closed. FAC-349 was also told to report the merge-blocked share against the return rule,
and that share is above it, in count (12 against 8) and in share (13 % against 7.5 %). Seldon applies or declines its
own rule; this filing puts the reading in front of it. The tail also widened (p80 and over-24-hour launches up), which
the median hides.
