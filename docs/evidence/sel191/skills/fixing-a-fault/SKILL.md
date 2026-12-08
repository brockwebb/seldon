---
name: fixing-a-fault
description: What to add around the existing debugging and test skills when a change is made because something keeps going wrong. Use when a failure has recurred, when a fix or a new parameter, threshold or limit is proposed, or when writing a task that changes how a system works.
---

# Fixing a fault

This skill is thin on purpose. Finding the cause and fixing it are already covered:

- **`diagnosing-bugs`** owns the loop: build a red-capable feedback loop, reproduce, hypothesise, instrument, fix with a regression test, post-mortem. Follow it as written.
- **`tdd`** owns the failing test first.
- **`reading-prior-art`** owns reading the prior art before building.

Do not restate those here. This skill adds only what they leave out, for a change to how a system works rather than a single bug.

## Before: is it a fault or an event

State what was measured, where the measurement is, and how often it happened. A thing seen once is noted. A thing seen repeatedly gets `diagnosing-bugs`. If nothing measures it yet, the first change is the sensor.

## Do what the sources say

After the prior-art read (`reading-prior-art`), do what the sources describe. Depart from them only with written evidence that this case differs. A preference is not evidence. Cite from held copies; anything else is marked "requires verification".

## The hypothesis is about the system, not only the bug

`diagnosing-bugs` Phase 3 tests "X is the cause". A change to machinery also needs: what the change will do, as numbers with bounds, and what result would refute it. Write it before building. Test it before the change is switched on (seeded faults, a replay over the record, a trial on a separate tree or a parked project). Record predicted beside actual. If the result refutes it, stop.

## Parameters

A threshold, limit, budget or window is a parameter, not a constant. Its range comes from the statistics of the long-run record (centre, spread, limits, computed the way a held process-control source computes them), with the same statistics over a recent window beside it to show drift.

## After it lands

Record predicted against actual for each event. Name the one number that shows the fix did what it claimed, and where it is recorded. The difference should shrink over time and never reach zero. Inside or outside its limits is a row in the record.

A change adds a sensor by default. It adds no stop, hold, alert or meeting unless the sources call for one and the record shows the need.

## When the operator sees it

Only when the evidence is contradictory or weak, when the experiment refutes the hypothesis and the next step is unclear, or when the choice needs a value only they hold. Clear evidence means proceed.

## The evidence trail

On disk, in the repository, findable later: the observation and its source; the cause and its record; what was read, with held copies named; the hypothesis, its refutation condition, the experiment and its numbers; the decision that governs the change; where the monitoring series is written. If these are not on disk, the fix did not follow this skill.
