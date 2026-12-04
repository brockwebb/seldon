# ADDENDUM 01 to the filing from factory: a task registered to land a merged block waits the same way, five blocks behind one unstarted queue

**Kind:** filing
**Filed by:** factory DIAG-008 (a read-only diagnosis the tick's age watch filed for the kind `blocked:return_unfiled`), 2026-12-04 about 00:45Z.

More instances of the filing's case, in a form its words do not name. Text below is factory's reading. Nothing here
asks seldon to build more than the filing already asks; it asks that items 1 to 3 be read to cover a merged block as
well as a kept branch.

## What was experienced

A task blocked `return_unfiled (merged)` has no kept branch to replay. Its work is on main; what is missing is one
RESULT section and two commands (`held_remedy`, `seldon/core/dispatch.py:2291`). The task that lands it is registered
last and waits behind work that has not started, exactly as a replay does.

- seldon SEL-106 blocked at 2026-12-03T03:21:58Z. Its landing, SEL-117, was registered at 03:53:10Z and launched at
  18:30:34Z: 14.62 h in the queue for a session that ran 236 s and spent 77,154 tokens. Twelve launches went ahead of
  it. Four of them (SEL-112, SEL-113, SEL-115, SEL-116) were answering tasks that then blocked the same way.
- Those four are landed by SEL-124 (registered 18:25:06Z), and all five are completed by SEL-125 (19:43:20Z, after
  SEL-124). At 2026-12-04T00:13Z neither had launched: SEL-119, SEL-120, REVIEW-011, SEL-121, SEL-118 and SEL-122
  went first by registration time, and SEL-123 is next. The five had then been blocked 20.9, 10.0, 9.0, 7.0 and
  5.9 h. SEL-124 also carries the fix of the cause (the Stop gate reads the consumer section), so the cause's fix
  waits in the same line as its effects.
- squiddy SQ-180 (blocked 18:17:19Z) and SQ-183 (19:57:18Z) are landed by SQ-190 (19:43:38Z) and SQ-191 (21:43:57Z).
  Neither had launched at 00:13Z.

## The filing's item 3, seen again

The held notice went out as a person's to resolve after the landing was registered:

- seldon SEL-115: `dispatch_held`, `owner: person`, at 18:29:29Z; SEL-124, whose title names it, was registered at
  18:25:06Z.
- squiddy SQ-180: `dispatch_held`, `owner: person`, at 21:25:24Z; SQ-190 was registered at 19:43:38Z.

## What factory's own count missed

Factory's watch read these seven as having nothing acting on them, because it reads a landing from the kept branch's
name (`scripts/silent_intervals.py` `names_kept_branch`) and a merged block has none. Factory FAC-235 fixes factory's
reading. It is one more reason for the filing's item 2: a header that says what a task lands would make the relation
a fact for both readers.

## Evidence

factory `docs/evidence/diag008/is_is_not.md` (tables 1, 4 and 5), `launches_seldon.txt`, `launches_squiddy.txt`,
`timeline_seldon.txt`, `timeline_squiddy.txt`; factory
`cc_tasks/2026-12-04_DIAG-008_why_blocked_return_unfiled_keeps_waiting_diagnosed_read_only_RESULT.md` condition 3.
Event-store lines: seldon `.git/seldon/events.jsonl` L18143, L18204, L18692, L18673, L18724, L18686; squiddy
`seldon_events.jsonl` L13743, L13790, L13817, L13820, L13830.
