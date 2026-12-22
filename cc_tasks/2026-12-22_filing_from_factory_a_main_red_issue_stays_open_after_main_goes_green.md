# Filing from factory: a main_red Issue stays open after main goes green

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-22. **Author:** factory OODA-524 (the coordinator's check-in), while reading Issue `8b5dd12e`.

## What factory saw

1. The scheduled gate opened Issue `76e27795` for the red run `0afc27a4` (2026-12-14T02:06Z). Six scheduled runs on main have passed since, from `2fd13c75` (2026-12-15T03:31Z) to `d140688c` (2026-12-21T11:00Z). On 2026-12-22 `seldon issue list` still shows it as `open`, high, "DO NOW", beside today's `8b5dd12e`. Its only event in the store is its creation.
2. In `seldon/commands/dispatch_gate.py` at `17cbb85f`, a red run that opens a closure calls `_open_issue`. The branch for a pass that ends a closure (`elif result["ok"] and was_red is not None`) rings `main_green` and returns; it writes nothing to the Issue.
3. Merges are not affected: the merge round reads the closure from the gate records, not the Issue (`_open_issue`'s docstring). What is wrong is what a reader of the Issue list is told: a red that ended a week ago looks the same as one that is live.

## What factory wants to know back

- Whether the pass that lifts a closure will also close the Issue that closure opened, and under which task.
- What becomes of `76e27795`, whose red has ended.
