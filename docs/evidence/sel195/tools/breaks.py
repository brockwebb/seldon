"""SEL-195 hand-made breaks (SEL-193's harness, re-pointed). `python breaks.py <tar> <break_id> <label> <pytest args>`

Extracts <tar> into /tmp/sel195/brk/<label>, applies one break (an exact, once-only text replacement, or a SEL-169
seed `SEED:<id>:<path>:<fn>` inserted by ast), links .env, and runs /tmp/sel195/run.sh there detached (junit + log
under /tmp/sel195/out/<label>.*). The caller polls the log for its EXIT line.

A break is looked up in BRANCH_BREAKS when the tree carries `seldon/core/merge_rule.py` (the branch) and the id is
there, else in BREAKS: a claim that moved into the rule module is broken where the branch keeps it."""
import os
import subprocess
import sys
import tarfile
from pathlib import Path

DW = "seldon/commands/dispatch_worktree.py"
MR = "seldon/core/merge_rule.py"
BREAKS = {
    # wiring breaks: whether `_merge` acts on the decision at all
    "WB1_regate_skipped": (DW,
        "            if overlap:\n                regated, gate = True, _gate(",
        "            if False:\n                regated, gate = True, _gate("),
    "WB2_regate_red_ignored": (DW,
        '                if not gate["ok"]:\n                    return blocked("regate_red", overlap,',
        '                if False:\n                    return blocked("regate_red", overlap,'),
    # WB5: a green re-gate is read as red, so the round blocks what it should merge (what only [green] could carry)
    "WB5_green_regate_blocks": (DW,
        '                if not gate["ok"]:\n                    return blocked("regate_red", overlap,',
        '                if True:\n                    return blocked("regate_red", overlap,'),
    "WB3_union_unchecked": (DW,
        '        if bad:\n            return blocked("union_invalid", sorted(bad), union=bad)',
        '        if False:\n            return blocked("union_invalid", sorted(bad), union=bad)'),
    # WB3 breaks the first call site only; the round checks the union files again inside the lease after its journal
    # commit moved main, so WB3b breaks the closure both sites call: the round never reads a verdict.
    "WB3b_union_never_checked": (DW,
        "        bad = {}\n        for path in WT.union_files(wt, writes):\n",
        "        bad = {}\n        for path in []:\n"),
    "WB4_housekeeping_never": (DW,
        "                if not set(arrived) <= housekeeping:\n",
        "                if True:\n"),
    # rule breaks on the base, where each rule is still inline in `_merge`
    "RB1_union_counted_in_overlap": (DW,
        "            overlap = sorted((set(moved) & set(writes)) - union)\n",
        "            overlap = sorted(set(moved) & set(writes))\n"),
    "RB2_shared_paths_not_housekeeping": (DW,
        '                housekeeping = set(WT.union_files(wt, arrived)) | set(cfg["shared_paths"])\n                if not',
        '                housekeeping = set(WT.union_files(wt, arrived))\n                if not'),
    "RB3_duplicates_ignored": (DW,
        '            if not check["ok"]:\n                bad[path] = {"malformed_lines"',
        '            if check["malformed"]:\n                bad[path] = {"malformed_lines"'),
}
# the same claims on the branch, broken where the branch keeps them (the rule module and its call sites)
BRANCH_BREAKS = {
    "WB1_regate_skipped": (DW,
        "            if decision[\"action\"] == MR.REGATE:\n                regated, gate = True, _gate(",
        "            if False:\n                regated, gate = True, _gate("),
    "WB3b_union_never_checked": (DW,
        "        return MR.union_verdict({path:",
        "        return {} and MR.union_verdict({path:"),
    "WB4_housekeeping_never": (DW,
        "                if not MR.housekeeping_only(",
        "                if True or not MR.housekeeping_only("),
    "RB1_union_counted_in_overlap": (MR,
        "    overlap = sorted((set(moved) & set(writes)) - set(union))\n",
        "    overlap = sorted(set(moved) & set(writes))\n"),
    "RB2_shared_paths_not_housekeeping": (MR,
        "    housekeeping = set(union_of_arrived) | set(shared_paths)\n",
        "    housekeeping = set(union_of_arrived)\n"),
    "RB3_duplicates_ignored": (MR,
        '        if not check["ok"]:\n            bad[path]',
        '        if check["malformed"]:\n            bad[path]'),
}


def main(argv):
    tar, bid, label, *pytest_args = argv
    root = Path("/tmp/sel195/brk") / label
    root.mkdir(parents=True, exist_ok=False)
    with tarfile.open(tar) as t:
        t.extractall(root)
    os.symlink("/Users/brock/GitHub/seldon/.env", root / ".env")
    branch = (root / MR).exists()
    if bid.startswith("SEED:"):
        # SEL-169's seed shape: a raise as the first statement of the function's body (always on here).
        import ast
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
        rel, old, new = spec
        path = root / rel
        text = path.read_text()
        if text.count(old) != 1:
            raise SystemExit(f"{bid}: expected the text once in {rel}, found {text.count(old)}")
        path.write_text(text.replace(old, new))
    p = subprocess.Popen(["bash", "/tmp/sel195/run.sh", label, *pytest_args], cwd=root, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(p.pid, root)


if __name__ == "__main__":
    main(sys.argv[1:])
