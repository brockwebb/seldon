"""SEL-196 hand-made breaks (SEL-193's and SEL-195's harness, re-pointed).

`python breaks.py <tar> <break_id> <label> <pytest args>`

Extracts <tar> into /tmp/sel196/brk/<label>, applies one break (an exact, once-only text replacement, or a SEL-169
seed `SEED:<id>:<path>:<fn>` inserted by ast), links the primary checkout's .env, and runs run.sh there detached
(junit + log under /tmp/sel196/out/<label>.*). The caller polls the log for its EXIT line. `NONE` applies no break.

A break is looked up in BRANCH_BREAKS when the tree carries `seldon/core/gate_record_rule.py` (the branch) and the id
is there, else in BREAKS: a claim that moved into the rule module is broken where the branch keeps it.
"""
import ast
import os
import subprocess
import sys
import tarfile
from pathlib import Path

DW = "seldon/commands/dispatch_worktree.py"
GRP = "seldon/core/gate_record.py"
CD = "seldon/core/dispatch.py"
RR = "seldon/core/gate_record_rule.py"
RUN = Path(__file__).with_name("run.sh")

BREAKS = {
    # ---- wiring breaks: whether the round acts on the record step at all
    # WB1: the round ignores the step's refusal and merges the tip it had
    "WB1_refusal_ignored": (DW,
        '            if not got["ok"]:\n                return blocked(got["reason"], got["files"], attempt=attempt, '
        '**got["detail"])\n',
        '            if not got["ok"]:\n                got = {"tip": tip, "record": got["detail"].get("record")}\n'),
    # WB1b: WB1, and the lease's re-check of the coverage after main moved (the second site) never blocks: the round
    # ignores every refusal of the record
    "WB1b_refusal_ignored_both_sites": [
        (DW, '            if not got["ok"]:\n                return blocked(got["reason"], got["files"], attempt=attempt, '
             '**got["detail"])\n',
         '            if not got["ok"]:\n                got = {"tip": tip, "record": got["detail"].get("record")}\n'),
        (DW, '                    if not cov["covered"]:\n                        return unmerged(GR.PASS_UNRECORDED',
         '                    if False:\n                        return unmerged(GR.PASS_UNRECORDED')],
    # WB8: the lease's re-check alone never blocks
    "WB8_lease_recheck_never_blocks": (DW,
        '                    if not cov["covered"]:\n                        return unmerged(GR.PASS_UNRECORDED',
        '                    if False:\n                        return unmerged(GR.PASS_UNRECORDED'),
    # WB2: the coverage after the run is read on the old tip, not on the commit that carries the new line
    "WB2_after_on_old_tip": (DW,
        "    after = _coverage(project_dir, cfg, wt, new_tip, gr, task_id)\n",
        "    after = _coverage(project_dir, cfg, wt, tip, gr, task_id)\n"),
    # WB3: a run whose outcome is not a pass commits no ledger line
    "WB3_fail_line_not_committed": (DW,
        '        c = GR.commit_ledger(wt, gr, tip, row["outcome"])\n',
        '        c = GR.commit_ledger(wt, gr, tip, row["outcome"]) if row["outcome"] == "pass" else '
        '{"commit": None, "stderr": ""}\n'),
    # WB4: an unrunnable gate opens no huddle
    "WB4_no_huddle": (DW,
        '    if row["outcome"] == "unrunnable":\n        missing = row.get("missing") or []\n',
        '    if False:\n        missing = row.get("missing") or []\n'),
    # WB5: the merge payload names a gate record even when none is declared
    "WB5_record_key_always": (DW,
        '            if record is not None:\n                merge["gate_record"] = record\n',
        '            if True:\n                merge["gate_record"] = record\n'),
    # WB6: a project that declares no record is refused as if it had one and no line
    "WB6_undeclared_refused": (DW,
        "        gr = cfg.get(GR.CONFIG_KEY)\n        record = None\n        if gr:\n",
        "        gr = cfg.get(GR.CONFIG_KEY)\n        record = None\n        if not gr:\n"
        "            return blocked(GR.PASS_UNRECORDED, [], attempt=attempt)\n        if gr:\n"),
    # WB7: the loader stops parsing the declaration
    "WB7_load_skips_parse": (CD,
        "        block[GR.CONFIG_KEY] = GR.parse(block.get(GR.CONFIG_KEY))\n",
        "        block[GR.CONFIG_KEY] = block.get(GR.CONFIG_KEY)\n"),
    # ---- rule breaks on the base, where each rule is still inline
    "RB1_oldest_decides": (GRP,
        "    for commit, passed, read_from in reversed(lines):\n",
        "    for commit, passed, read_from in lines:\n"),
    "RB2_housekeeping_ignored": (GRP,
        "        if rest and not rest <= set(housekeeping(sorted(rest))):\n",
        "        if rest:\n"),
    "RB3_unrunnable_last_unrecorded": (DW,
        '        if last and last["outcome"] == "unrunnable":\n',
        "        if False:\n"),
    "RB4_after_unchecked": (DW,
        '    if not after["covered"]:\n        return _refusal(GR.PASS_UNRECORDED',
        "    if False:\n        return _refusal(GR.PASS_UNRECORDED"),
    "RB5_deferred_dropped": (DW,
        'deferred=None if last else "filing_lock")',
        "deferred=None)"),
}
# The same claims on the branch, broken where the branch keeps them (the rule module and its call sites).
BRANCH_BREAKS = {
    "WB1_refusal_ignored": (DW,
        '            if not got["ok"]:\n                return blocked(got["reason"], got["files"], attempt=attempt, '
        '**got["detail"])\n',
        '            if not got["ok"]:\n                got = {"tip": tip, "record": got["detail"].get("record")}\n'),
    "WB2_after_on_old_tip": (DW,
        "            after = _coverage(project_dir, cfg, wt, new_tip, gr, task_id)\n",
        "            after = _coverage(project_dir, cfg, wt, tip, gr, task_id)\n"),
    "RB1_oldest_decides": (RR,
        "    for commit, passed, read_from in reversed(lines):\n",
        "    for commit, passed, read_from in lines:\n"),
    "RB2_housekeeping_ignored": (RR,
        "        if rest and not rest <= set(housekeeping(sorted(rest))):\n",
        "        if rest:\n"),
    "RB3_unrunnable_last_unrecorded": (RR,
        '    if last and last["outcome"] == "unrunnable":\n',
        "    if False:\n"),
    "RB4_after_unchecked": (RR,
        '    if not after["covered"]:\n        return refusal(PASS_UNRECORDED',
        "    if False:\n        return refusal(PASS_UNRECORDED"),
    "RB5_deferred_dropped": (RR,
        'deferred=None if last else FILING_LOCK)',
        "deferred=None)"),
}


def main(argv):
    tar, bid, label, *pytest_args = argv
    root = Path("/tmp/sel196/brk") / label
    root.mkdir(parents=True, exist_ok=False)
    with tarfile.open(tar) as t:
        t.extractall(root)
    os.symlink(Path(os.environ["SELDON_PRIMARY_CHECKOUT"]) / ".env", root / ".env")
    branch = (root / RR).exists()
    if bid.startswith("SEED:"):
        # SEL-169's seed shape: a raise as the first statement of the function's body (always on here).
        _, sid, rel, fn = bid.split(":")
        path = root / rel
        lines = path.read_text().splitlines(keepends=True)
        node = next(n for n in ast.walk(ast.parse("".join(lines)))
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == fn)
        first = node.body[0]
        lines.insert(first.lineno - 1, f'{" " * first.col_offset}raise RuntimeError("SEL169_SEED_{sid}")\n')
        path.write_text("".join(lines))
    elif bid != "NONE":
        spec = BRANCH_BREAKS.get(bid) if branch and bid in BRANCH_BREAKS else BREAKS.get(bid)
        if spec is None:
            raise SystemExit(f"unknown break {bid}")
        for rel, old, new in (spec if isinstance(spec, list) else [spec]):
            path = root / rel
            text = path.read_text()
            if text.count(old) != 1:
                raise SystemExit(f"{bid}: expected the text once in {rel}, found {text.count(old)}")
            path.write_text(text.replace(old, new))
    p = subprocess.Popen(["bash", str(RUN), label, *pytest_args], cwd=root, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(p.pid, root)


if __name__ == "__main__":
    main(sys.argv[1:])
