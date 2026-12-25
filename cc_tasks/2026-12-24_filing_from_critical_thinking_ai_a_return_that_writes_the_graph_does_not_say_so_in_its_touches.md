# Filing from critical-thinking-ai: a return's Touches names only its own evidence folder, so with two lanes a return that writes the graph can run beside another writer of it

**Kind:** filing
**Filed by:** critical-thinking-ai
**Date:** 2026-12-24
**Reporter:** critical-thinking-ai CTAI-179 (dispatched), which opened the book's second lane.

## What was experienced

- `seldon cc return` writes `**Exclusive:** no` and `**Touches:** docs/evidence/<token>/` (`default_touches`, SEL-126) into a return whose section sets neither.
- In the seven days to 2026-12-25T04:28Z, eight of the book's merged returns wrote files under `graphs/critical-thinking-evidence/`: CTAI-105, 107, 125, 128, 135, 147, 149 and 151. Each finish lists them as `undeclared_writes`. Their Touches lines named only their evidence folders.
- One lane kept them apart from other writers. From CTAI-179 the book runs two.
- Two such returns were open that night, CTAI-174 and CTAI-176. A Desktop thread and CTAI-179 kept them apart from the other graph writers by adding `precedes` edges by hand, having read each file.
- `dispatch.resources` did not help: it binds only a task that names the resource, and the return's writer names none. `returns.headers` is read from the answering repository's `seldon.yaml`, so the receiving repository, which knows what its returns write, has nowhere to say it.

## Evidence (critical-thinking-ai, on CTAI-179's branch until it lands)

- `docs/evidence/two_lanes/reading_2026-12-25.txt`: the finishes, from the event store, and `reading.py` that counts them.
- `docs/evidence/two_lanes/opt_in.md`: the opt-in and how two writers are kept apart today.
