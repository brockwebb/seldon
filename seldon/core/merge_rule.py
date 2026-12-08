"""The merge decision: the merge stage's rule module (AD-041-R1, R2; SEL-195, plan item 5).

A merge round (`commands/dispatch_worktree.py:_merge`) rebases a finished task's branch onto main, re-gates it when
main changed what it wrote, checks its append-only files, and fast-forwards main under the pass lease. Three of the
round's decisions are rules over facts the round has already read. They live here, and they are tested here
(`tests/test_merge_decision.py`):

1. `regate_decision`: after the rebase, whether the round must re-run the gate, and on which files.
2. `housekeeping_only`: inside the lease, whether main moved only by housekeeping commits. If it did, the round
   rebases over the move where it stands. If not, it starts a new round. `_regate_unchanged` asks the same question.
3. `union_verdict`, over `check_union_text`: which `merge=union` files block the merge as `union_invalid`.

The plan names one function, `merge_decision(facts)`. The round takes these three decisions at three points, with a
rebase, a gate run and a journal commit between them, so one function of all the facts would have to run those
effects first. The module is the stage's API instead (R2). This departs from the plan's name only, and SEL-195's
RESULT records it.

Rules only (AD-041-R1): every function here takes facts and returns a decision. None of them touches git, a file, the
graph, a child process or the clock, and the module imports only the standard library. The round reads the facts
(`worktree.changed_files`, `worktree.union_files`, `worktree.show`) and applies the decision. No event, refusal or
merge outcome changed when the rules moved here (AD-041-R8).

Prior art: the merge queue's "not rocket science rule" (Graydon Hoare's bors, 2014): main only ever moves to a commit
that was tested as it will land. Hence the re-gate when a rebase changed what the branch wrote. Functional core,
imperative shell (Bernhardt, 2012) is the split between this module and `_merge`, which AD-041 adopts.
"""
from __future__ import annotations

import json
from typing import Iterable

# `regate_decision`'s actions. REGATE_UNAVAILABLE is also the merge-blocked reason the round records.
NO_REGATE = "none"
REGATE = "regate"
REGATE_UNAVAILABLE = "regate_unavailable"


def regate_decision(moved: Iterable[str], writes: Iterable[str], union: Iterable[str], gate_declared: bool) -> dict:
    """Whether a rebased branch must be re-gated: `{action, overlap}`.

    `moved` are the files main changed since the branch forked, `writes` the files the branch changed, and `union`
    the branch's `merge=union` files. The overlap is the files both changed, less the union files. The union check
    reads their merged content instead, and every merge moves the event store, so counting them would re-gate every
    task whose main moved at all.

    No overlap: NO_REGATE. An overlap with no gate declared: REGATE_UNAVAILABLE. A serial project need not declare a
    gate (FRICTION-002), and a task whose files main changed under it is not merged on faith. Otherwise: REGATE on
    the overlap.
    """
    overlap = sorted((set(moved) & set(writes)) - set(union))
    if not overlap:
        return {"action": NO_REGATE, "overlap": []}
    if not gate_declared:
        return {"action": REGATE_UNAVAILABLE, "overlap": overlap}
    return {"action": REGATE, "overlap": overlap}


def housekeeping_only(arrived: Iterable[str], union_of_arrived: Iterable[str], shared_paths: Iterable[str]) -> bool:
    """True when every file that arrived on main is housekeeping: a `merge=union` file (`union_of_arrived`, the
    union subset of `arrived`) or a configured `shared_paths` entry.

    The sweep under the pass lease makes such a move whenever a ledger or the store has new lines. It cannot conflict
    and is outside the re-gate, so `_merge` rebases over it inside the lease rather than spend a merge attempt.
    `_regate_unchanged` uses the same test: a failed regate is not re-run while main has changed only housekeeping."""
    housekeeping = set(union_of_arrived) | set(shared_paths)
    return set(arrived) <= housekeeping


def check_union_text(data: bytes, key: str, base: bytes | None = None) -> dict:
    """Decision 4's post-merge check on one `merge=union` file's content.

    Every non-empty line must parse as a JSON object, and `key` must be unique among the lines that carry it. The
    union driver keeps both sides' lines. It cannot see a line that lost its newline (two records fused into one
    unparseable line), or a record both sides appended under one id, so the check reads the result rather than
    trusting the driver.

    With `base` (main's content before the merge), only what the merge ADDED is judged. A line present in `base` is
    not the branch's, so a defect already on main does not block every task that appends to the file. An added line
    is still a duplicate when its key is already in `base`.

    Returns `{ok, malformed: [line numbers], duplicates: [key values]}`. Moved here from `core/worktree.py` by SEL-195,
    unchanged. `worktree.check_union_text` is this function.
    """
    def decode(raw):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            return None
        return obj if isinstance(obj, dict) else None

    base_lines: dict[str, int] = {}
    seen: set = set()
    for raw in (base or b"").decode("utf-8", errors="replace").splitlines():
        if raw.strip():
            base_lines[raw] = base_lines.get(raw, 0) + 1
            obj = decode(raw)
            if obj is not None and key in obj:
                seen.add(obj[key])
    malformed, dupes = [], []
    for n, raw in enumerate(data.decode("utf-8", errors="replace").splitlines(), start=1):
        if not raw.strip():
            continue
        if base_lines.get(raw, 0) > 0:
            base_lines[raw] -= 1   # this occurrence came from main
            continue
        obj = decode(raw)
        if obj is None:
            malformed.append(n)
            continue
        if key in obj:
            if obj[key] in seen and obj[key] not in dupes:
                dupes.append(obj[key])
            seen.add(obj[key])
    return {"ok": not malformed and not dupes, "malformed": malformed, "duplicates": dupes}


def union_verdict(texts: dict, key: str) -> dict:
    """The union files that block a merge as `union_invalid`, each with what is wrong with it.

    `texts` maps each of the branch's `merge=union` files to `(tip, base)`: its content at the tip (b"" when absent)
    and on main before the merge (None when absent). Returns `{path: {malformed_lines, duplicate_ids}}` for every file
    whose `check_union_text` fails, and `{}` when all pass."""
    bad = {}
    for path, (data, base) in texts.items():
        check = check_union_text(data, key, base=base)
        if not check["ok"]:
            bad[path] = {"malformed_lines": check["malformed"], "duplicate_ids": check["duplicates"]}
    return bad
