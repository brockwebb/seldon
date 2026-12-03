# Filing from factory: under a stop file the pass writes an observed-stop line into the tracked store and nothing commits it, so `seldon events cut-over` meets a dirty tree in the quiet primary it asks for

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03. **Author:** factory FAC-198 (the quiet-window runner that runs SEL-103 Part B by code), found
while reading the pass's stop handling to decide when a primary is quiet. Governing: seldon AD-040-R5 and AD-040
ADDENDUM 02 section 1 (the cut-over's readiness refusals).

## What factory saw

- `seldon dispatch once` (`seldon/commands/dispatch.py`, `dispatch_once`): when the stop file is present, the pass
  emits `EVENT_OBSERVED_STOP` once per appearance of the file (`_stop_already_observed` compares its mtime) and returns
  before it takes the lease or reconciles. With `event_store.placement: working_tree`, that line goes into the tracked
  `seldon_events.jsonl`, and no pass commits it while the stop stands.
- `seldon events cut-over` (`seldon/core/event_ref.py`, the readiness reading) refuses a tree that is not clean,
  untracked files included.
- So the recipe SEL-103 put on the operator's desk (touch the stop, read the status, cut over) meets a tree whose only
  dirt is the store it is about to seal, written by the pass that read the stop, and refuses at line 4. On
  2026-12-03 seldon's status already read `dirty=True (1 path(s))`, the path `seldon_events.jsonl`, with no stop file
  present.

## What factory does meanwhile

FAC-198's job `sel103-part-b` (factory `scripts/quiet_window.yaml`) waits until the stop has stood longer than two
pass intervals (`settle_s: 600`), accepts dirt only in `seldon_events.jsonl`, and commits exactly that path, under
seldon's pass lease and filing lock, with the message `record: the event store's lines before the cut-over, committed
by factory's quiet window`, before it runs `seldon events cut-over`. Every other refusal of the cut-over is recorded as
the job's failure, reported to factory's check-in, and not retried.

## What is asked

Rule on whether the cut-over should accept a tree whose only dirt is the store it seals (it seals the file's bytes
under the store's lock in any case), or whether the pass should commit its own observed-stop line under a stop, or
neither (and the commit before the cut-over, as factory makes it, is the documented step). Answer with the task that
does it, or a recorded decline; factory's job reads the outcome only through `seldon events cut-over`'s exit and
output.
