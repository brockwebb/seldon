# SEL-179: what two lanes should do, written before the change

**Written:** 2026-12-07, by the SEL-179 session (task a9499a5d), before any change to `dispatch.max_parallel`.
**Binds from:** the commit on main that sets seldon's `dispatch.max_parallel: 2` with its AD-037-R9 opt-in record. SEL-179
did not make that change (its stop condition 2, see its RESULT); SEL-181 does, and this prediction is its
pre-registration. The ten launches below are the first ten `dispatch_launched` events after that commit lands on main.
**Instrument:** `docs/evidence/sel179/sensors.py` (read-only, zero tokens). Baseline output:
`docs/evidence/sel179/sensors_baseline_7d.md`, window 2026-11-30T16:00Z to 2026-12-07T16:00Z. Lane busy share:
factory's FAC-296 script, `docs/evidence/sel179/flow_7d.md`.

## The baseline (last 7 days, one lane)

- `seldon dispatch status` at 2026-12-07T16:0xZ (`dispatch_status_2026-12-07.txt` line 7): last 7 days: 107
  launch(es), wait median 7.9 h, p80 10.7 h, 3 over 24 h; 97 merged, 9 merge-blocked (8% of finishes).
- Lane (2026-11-30T00:00Z to 2026-12-07T16:00Z, 184.0 h): busy 161.24 h (88%); idle 22.76 h (12%), of which 20.24 h
  with at least one task open (`flow_7d.md` section 5; an upper bound on avoidable idle).
- Red gates at `merge_gate` and `regate`: **8 of 44 = 18.2%** with every red; **8 of 44 = 18.2%** leaving out reds
  whose failed files all lie in the load-sensitive list (`sensors.LOAD_SENSITIVE`, from SEL-172's RESULT via
  ADDENDUM 01). No red in the window was confined to that list.
- Overlapping launch intervals of two tasks: 0. Merges refused with another task merged during the interval: 0 of 8.

## The hypothesis

Over the first ten launches with `max_parallel: 2`:

1. **Zero** pairs of code-changing tasks run at once (sensor (a), "both code-changing").
2. The red-gate rate does **not rise** above 18.2% (8 of 44) by more than one gate's worth: with about ten gates in the
   window, at most 3 reds (30%) is within what the baseline's own rate gives (binomial, n=10, p=0.182: P(X >= 4) is
   0.091). And **zero** reds attributable to load: a red gate whose failed files all lie in
   `LOAD_SENSITIVE` while another task's launch interval overlapped the gate (sensor (b), "attributable to load:
   True").
3. The lane's idle time while a read-only task is ready falls to near zero: no read-only task (Touches only under
   `docs/evidence/` or `docs/design/`) waits longer than one pass interval while the second slot is free.

## What refutes it

- Any pair of code-changing tasks running at once (sensor (a) "both code-changing" above 0); or
- any red gate attributable to load as defined above (sensor (b)); or
- four or more red gates in the first ten (sensor (b), red all).

Counting is mechanical: run `sensors.py` with `--since` at the opt-in commit's time and read the three lines.

## The remedy if refuted

`dispatch.max_parallel` back to 1 by a one-line task, and a register record amending the opt-in that says why. The
first sign expected under two lanes is `tests/test_dispatch_first_article.py::test_plant_a_first_article_pass_continues_the_loop`
(a one-shot inspection after `time.sleep(0.3)`, red 3 of 3 at load average about 6 in SEL-172); it is not fixed here.
