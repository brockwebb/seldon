# SEL-235 step 1: every declared block AD-038-R9 lifted, read from the record

**Read:** 2026-12-13, by SEL-235's session, with `/tmp/sel235/scan.py` (reproduced below). It reads every event store
under the operator's `GitHub/` directory: `.git/seldon/events.jsonl` (the placement since the cut-over, AD-040-R1)
and `seldon_events.jsonl` (the working-tree placement), 22 stores in all. Those include factory, seldon, squiddy,
critical-thinking-ai, hazbrief-mcp, ai-readiness-kg, aacps-ai-policy and arnold. For each `dispatch_redrive` with
`stop_reason: waits_on_satisfied`, it prints the block event the redrive `answers`, the reason the redrive cleared
(`cleared_block_reason`, which is the reason stored on the block), and the task's `waits_on_external` as last written
before the lift. Those waits come from its `artifact_created` or a later `artifact_updated`.

**Result:** four lifts, all in factory's and seldon's stores, none in any other. **The filing's four rows are
confirmed**: same tasks, times and reasons. Two details the filing did not give are added from the record. The
waits each task held at its lift are listed below. Every block was moved by actor `desktop`, from `proposed` or
`accepted`, so each was a declared block with no dispatcher claim. No reason opens "waits on", and in none does the
reason name its own wait.

| lifted at (UTC) | repo | task | blocked at, by, from | its waits at the lift | the stored reason (verbatim) | under AD-038-R55 |
|---|---|---|---|---|---|---|
| 2026-12-06T10:28:57Z | factory | `1a782d07` (FAC-311) | 10:28:10Z, desktop, proposed | `squiddy:f7af8575` | held by the factory coordinator (Desktop thread FCT-16, 2026-12-06 05:30 EST) on the operator's word to fix root causes in order: FAC-312 (the scoped gate), then FAC-313 and FAC-314, land first. This one (squiddy's answer on temporary folders) is next after them. Unblock by hand after FAC-312 has merged. | hold (does not open "waits on") |
| 2026-12-06T18:20:58Z | seldon | `2c1bbd23` (SEL-164) | 18:14:29Z, desktop, proposed | `factory:e5e311c8` | held by the factory coordinator (Desktop thread FCT-17, 2026-12-06 13:18 EST) on the operator's word: everything stops and all attention goes to one fault, that a small change runs the whole suite. Only SEL-169 runs in seldon. Release with state=accepted when he says the lines are open. | hold |
| 2026-12-07T03:04:32Z | seldon | `2c1bbd23` (SEL-164) | 03:00:25Z, desktop, accepted | `factory:e5e311c8` | held by the factory coordinator (Desktop thread FCT-17, 2026-12-06 22:05 EST) on the operator's word: one task at a time on one fault. SEL-172 and SEL-174 run first. The dispatcher redrove this task at 13:20 EST three minutes after an earlier hold; if it does so again the coordinator leaves it. Release with state=accepted. | hold |
| 2026-12-08T22:56:54Z | factory | `b0a7c133` (FAC-326) | 22:51:48Z, desktop, proposed | `seldon:e4087f82` (SEL-158) | SEL-194 reopen plan: FAC-326 applies SEL-158, which seldon SEL-170 (held) replaces under DN-024 decision 3; apply both once SEL-170 lands. | hold |

Each row is a case in `tests/test_a_declared_hold_is_not_lifted_by_its_waits.py`
(`test_every_recorded_hold_and_a_reasonless_block_read_as_a_hold`), checked against the shape of FAC-326's wait.

What else the record shows:

- In none of the four is the lifted block's reason about the waits. Three are holds on the operator's or the
  coordinator's word, and two of those say outright that only a hand releases them ("Unblock by hand",
  "Release with state=accepted"). FAC-326's reason names SEL-158, which is its wait, and SEL-170, which was not.
  SEL-170 was added as a wait by OODA-347 on 2026-12-09T11:45:07Z (factory event `338e32b9`), after the lift.
- hazbrief-mcp's one `waits_on_satisfied` match is the text of the imported decision AD-038-R9, not a redrive. The
  same holds for seldon's third match.
- The same task (SEL-164) was held twice and lifted twice, about four and six minutes after each hold. The second
  hold's reason records the first lift.
- No lift appears after 2026-12-08T22:56:54Z in any store.
- Live state, 2026-12-13 (`/tmp/sel235/live.py`, a read of each graph for blocked ResearchTasks with
  `waits_on_external`): 0 in seldon (`seldon-seldon-self`), factory, squiddy, critical-thinking-ai, hazbrief-mcp and
  ai-readiness-kg. Merging the change therefore keeps no block that the old rule would have lifted, and lifts none
  the old rule would have kept.

## The scanner

```python
"""SEL-235 step 1: every dispatch_redrive with stop_reason waits_on_satisfied, and the block it lifted."""
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
stores = []
for d in sorted(root.iterdir()):
    for rel in (".git/seldon/events.jsonl", "seldon_events.jsonl"):
        f = d / rel
        if f.is_file():
            stores.append((d.name, rel, f))
print("stores read:", len(stores))
for name, rel, f in stores:
    ev = []
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    byid = {e.get("event_id"): e for e in ev}
    for i, e in enumerate(ev):
        p = e.get("payload") or {}
        if e.get("event_type") == "dispatch_redrive" and p.get("stop_reason") == "waits_on_satisfied":
            blk = byid.get(p.get("answers")) or {}
            bp = blk.get("payload") or {}
            reason = p.get("cleared_block_reason")
            waits = None
            for x in ev[:i]:
                xp = x.get("payload") or {}
                if x.get("event_type") in ("artifact_created", "artifact_updated") and xp.get("artifact_id") == p.get("task_id"):
                    props = xp.get("properties") or {}
                    if "waits_on_external" in props:
                        waits = props["waits_on_external"]
            print(json.dumps({"repo": name, "store": rel, "redrive_at": e.get("timestamp"), "task": p.get("task_id"),
                              "block_event": p.get("answers"), "blocked_at": blk.get("timestamp"),
                              "blocked_by": blk.get("actor"), "from_state": bp.get("from_state"),
                              "block_reason": reason, "waits_at_lift": waits}))
```

Run as `python3 -I scan.py <the directory holding the repositories>`.
