# Filing from factory: seldon verify's protected-paths check is never run in a project with a coordination lane

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory FAC-96 (the return of SEL-066), a dispatched Claude Code session.

## What was experienced

FAC-96 declared `dispatch.protected_paths: ['bank/grants/**', 'for_operator/done/**']` in factory's `seldon.yaml` and
ran `seldon verify` once, as SEL-066's return asks. The check printed:

    ⚠ Protected paths       not checked: the dispatch block: dispatch.coordination_lane has unknown key(s) ['_re']: expected name_pattern, slots, writes, merge_wait_s

## What the evidence shows

`seldon/core/dispatch.py` `load_dispatch_config` writes its loaded values back into the caller's dict
(`block[LN.LANE_KEY] = LN.load_lane(...)`), and the loaded lane carries `_re` (`seldon/core/lane.py` line 87). A second
`load_dispatch_config` over the same parsed config then reads that `_re` as an unknown key and refuses. In `seldon
verify` an earlier check loads the block first, so `check_protected_paths` (verify.py line 466) is always refused in a
project that declares `dispatch.coordination_lane`.

Reproduced on factory's `seldon.yaml` (seldon main, 2026-11-29):

    cfg = yaml.safe_load(open("seldon.yaml"))
    check_protected_paths(p, cfg)   # pass: 2 protected pattern(s), each matching a tracked path
    load_dispatch_config(p, cfg)
    check_protected_paths(p, cfg)   # DispatchConfigError: coordination_lane has unknown key(s) ['_re']

The merge round itself is not affected: `dispatch_worktree.py` loads the block once (line 684) and reads
`protected_paths` from that (line 1342).

## What factory asks

That `load_dispatch_config` not mutate the dict it is given (copy the block before loading into it), or that verify
hand each check its own parse, with a test that loads one parsed config twice. Until then factory reads the check by
calling `check_protected_paths` on a fresh parse; it passes.
