# SEL-375 Part A step 4: the number that would make Part B not worth building, written before the count

Committed before `tools/replay.py` was first run.

**Counted:** factory's passes of 2026-12-26 to 2026-12-29 refused whole for a producer in phase `pass`, seldon or
squiddy. A pass both producers held counts as let through only when both leases were in a let-through stretch.

**Let through** means the moment factory read the lease fell in one of two stretches of the producer's pass:

- `evaluate`: from the last reading of the tree before the queue is evaluated, to the end of the alarms;
- `launch`: from the last step before the usage-limit gate, to the end of the pass.

Neither moves a file a consumer's launch reads (`reading.md` section 2). Everything else counts as held: the release
step, the sweeps, the reconcile, the OODA source, the cadence, the steps that can merge, and any read the step rows
cannot place.

**Not worth building:** fewer than one third of those passes are let through. Basis: ADDENDUM 16 was built on 8 of 24
(33%), the smallest share this rule has been changed for. Below it, Part B changes no rule (its step 4).
