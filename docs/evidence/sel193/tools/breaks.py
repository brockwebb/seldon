"""SEL-193 hand-made breaks. `python breaks.py <tar> <break_id> <label> <pytest args...>`

Extracts <tar> into /tmp/sel193/brk/<label>, applies one break (an exact, once-only text replacement), links .env, and
runs /tmp/sel193/run.sh there (junit + log under /tmp/sel193/out/<label>.*). Detached by launch.py's caller."""
import os
import subprocess
import sys
import tarfile
from pathlib import Path

BREAKS = {
    # rule breaks (H3)
    "RB1_touches_overlap_empty": ("seldon/core/dispatch.py",
        '    shared = [r for r in a.get("resources") or [] if r in (b.get("resources") or [])]\n',
        '    return []\n    shared = [r for r in a.get("resources") or [] if r in (b.get("resources") or [])]\n'),
    "RB2_exclusive_holds_nothing": ("seldon/core/dispatch.py",
        '            elif slots > 0:\n                launch.append(cand["task_id"])\n                slots -= 1\n'
        '            held.append(cand)\n            continue\n',
        '            elif slots > 0:\n                launch.append(cand["task_id"])\n                slots -= 1\n'
        '            continue\n'),
    "RB3_fifo_ignores_first": ("seldon/core/dispatch.py",
        '    first = set(first or ())\n    return LN.order(',
        '    first = set()\n    return LN.order('),
    "RB4_finished_first_no_kept": ("seldon/core/dispatch.py",
        '    for tid in OP.kept_candidates(events):\n        if branch_exists(last[tid]["branch"]):\n',
        '    for tid in []:\n        if branch_exists(last[tid]["branch"]):\n'),
    "RB5_redrive_first_empty": ("seldon/core/optimistic.py",
        '    out = set()\n    for tid in kept_candidates(events):\n        m = EW.measured_writes(project_dir, branch, '
        'events, tid)\n        if m["source"] == EW.SOURCE_KEPT_BRANCH and EW.non_union(',
        '    out = set()\n    for tid in []:\n        m = EW.measured_writes(project_dir, branch, '
        'events, tid)\n        if m["source"] == EW.SOURCE_KEPT_BRANCH and EW.non_union('),
    # wiring breaks (which whole-pass test carries each wiring claim)
    "WB1_wait_line_unprinted": ("seldon/commands/dispatch_worktree.py",
        "        if why:\n            click.echo(f\"  {r['task_id'][:8]} waits (",
        "        if why and False:\n            click.echo(f\"  {r['task_id'][:8]} waits ("),
    "WB2_pass_plans_without_running": ("seldon/commands/dispatch_worktree.py",
        '    plan = _plan(ready, running, cfg, lane)\n    chosen = [r for r in ready if r["eligible"]]\n    # SEL-054',
        '    plan = _plan(ready, [], cfg, lane)\n    chosen = [r for r in ready if r["eligible"]]\n    # SEL-054'),
    "WB3_queue_orders_without_first": ("seldon/commands/dispatch.py",
        "first=_redrive_first(project_dir, cfg, driver, database))",
        "first=())"),
    "WB4_exclusive_launched_detached": ("seldon/commands/dispatch_worktree.py",
        '        if r["concurrency"]["exclusive"] and not r.get("lane"):\n',
        '        if False:\n'),
    "NONE": None,
}

tar, bid, label, *pytest_args = sys.argv[1:]
root = Path("/tmp/sel193/brk") / label
root.mkdir(parents=True, exist_ok=False)
with tarfile.open(tar) as t:
    t.extractall(root)
os.symlink("/Users/brock/GitHub/seldon/.env", root / ".env")
spec = BREAKS.get(bid)
if bid.startswith("SEED:"):
    # SEL-169's seed shape: a raise as the first statement of the function's body (always on here).
    import ast
    _, sid, rel, fn = bid.split(":")
    path = root / rel
    lines = path.read_text().splitlines(keepends=True)
    node = next(n for n in ast.walk(ast.parse("".join(lines)))
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == fn)
    first = node.body[0]
    indent = " " * first.col_offset
    lines.insert(first.lineno - 1, f'{indent}raise RuntimeError("SEL169_SEED_{sid}")\n')
    path.write_text("".join(lines))
elif spec:
    rel, old, new = spec
    path = root / rel
    text = path.read_text()
    assert text.count(old) == 1, (bid, text.count(old))
    path.write_text(text.replace(old, new))
p = subprocess.Popen(["bash", "/tmp/sel193/run.sh", label, *pytest_args], cwd=root, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(p.pid, root)
