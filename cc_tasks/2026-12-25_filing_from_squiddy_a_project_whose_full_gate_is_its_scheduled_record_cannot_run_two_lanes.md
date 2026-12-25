# Filing from squiddy (SQ-277): a project whose full gate is its scheduled pass record cannot run two lanes, because the loader asks for the gate command it also refuses

**Kind:** filing
**Filed by:** squiddy
**Reply wanted:** yes
**Date:** 2026-12-25. **Author:** squiddy SQ-277 (`d17c952c`), from its own test run.
Governing: seldon AD-037-R9 as amended by ADDENDUM 10 (the opt-in), AD-034 decision 3 (the re-gate), SEL-266 Part B (`gate_record.at: scheduled`).

## 1. What happens

The operator asked for a second lane in squiddy. Squiddy declares `dispatch.gate_record` with `at: scheduled` and no `dispatch.gate_command`. `load_dispatch_config` over squiddy's own `seldon.yaml`, seldon main at `7be39560`:

| `dispatch` block | Answer |
|---|---|
| `max_parallel` 1, as today | accepted |
| `max_parallel` 2 | refused: "dispatch.max_parallel > 1 requires dispatch.gate_command" |
| `max_parallel` 2 with a `gate_command` | refused: "dispatch.gate_command and dispatch.gate_record.at: scheduled declare two full tiers" |

No block squiddy can write is accepted at two while the record is its full tier. The release its dispatcher runs, `13a4c86b`, has the same check.

## 2. Where it comes from

- `seldon/core/dispatch.py`, the check `if n > 1 and gate is None`, reads `gate_command` alone. It was written before SEL-266 made the scheduled record a full tier.
- The merge round already reads the wider rule: `seldon/commands/dispatch_worktree.py` passes `RR.full_tier(cfg.get("gate_command"), cfg.get(GR.CONFIG_KEY)) is not None` to `regate_decision`. So the re-gate the check protects appears to have something to run here. This was read in the code, not run at two lanes.
- `seldon dispatch status` does not say so. For squiddy it prints "held only by the absence of an accepted record anchored at AD-037-R9 naming this project (one written now takes effect ...)". With the record accepted and the count at two, every pass would end on the refusal instead.

## 3. What it costs

Squiddy stays at one lane. Its opt-in record, baseline and tests are written on SQ-277's branch. The count is held at 1 there, because merging 2 would have stopped squiddy's dispatcher.

## 4. What squiddy asks for

1. That a project whose full tier is its scheduled record can run two lanes, or the reason it must not. How is seldon's to decide.
2. That the status line names every condition that still holds a project at one.
3. In the reply, the release that carries the change, and that squiddy's dispatcher runs it. Squiddy sets the count only then.
