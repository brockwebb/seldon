"""DIAG-009 evidence: what seldon's own readers answer for the checks and the finish of each task of the class in
ai-readiness-kg, 2026-12-10 to 2026-12-11. Read-only: it reads one event store and one task file per task, calls
`dispatch_worktree.evidential_check` and `gate_evidence`, and prints. It writes nothing.

Run from a seldon checkout (the tree first on PYTHONPATH):

    PYTHONPATH=. python docs/evidence/diag009/evidence_reading.py <ai-readiness-kg primary checkout>

The output kept beside this file is `evidence_reading.txt`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from seldon.commands import dispatch_worktree as W

#: The tasks of the class in the 14-day window, and the two beside them that did have an evidential check.
TASKS = {
    "796e69e7": "AR-005", "6fbe9989": "AR-006", "266c8ffd": "AR-007", "3df3da39": "AR-008",
    "af834a6a": "AR-010", "75f34da7": "AR-009",
}
#: AR-009's branch, kept unmerged; its task file on that branch is the one its session's Stop gate read.
AR009_BRANCH = "worktree-virtual-zooming-harp"


def main(argv: list) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    repo = Path(argv[1])
    store = repo / "seldon_events.jsonl"
    if not store.is_file():
        print(f"no event store at {store}", file=sys.stderr)
        return 2
    finishes = {}
    with store.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if '"dispatch_finished"' not in line:
                continue
            e = json.loads(line)
            if e.get("event_type") != "dispatch_finished":
                continue    # a later record that quotes a finish (a redrive, a hold) is not a finish
            p = e.get("payload") or {}
            code = TASKS.get(str(p.get("task_id") or "")[:8])
            if code:
                finishes.setdefault(code, []).append((n, e["timestamp"], p))
    for code in sorted(finishes):
        for n, at, p in finishes[code]:
            sg = p.get("stop_gate") or {}
            m = p.get("merge") or {}
            src = repo / p["source_file"]
            text = src.read_text(encoding="utf-8") if src.is_file() else ""
            checks = W.task_checks(text) if text else []
            print(f"{code} finish at {at} (store line {n}): outcome {p.get('outcome')}"
                  f"{' / ' + str(m.get('reason')) if m.get('reason') else ''}")
            print(f"  recorded stop_gate: verdict {sg.get('verdict')}, checks_run {sg.get('checks_run')}, "
                  f"checks_evidential {sg.get('checks_evidential')}")
            print(f"  gate_evidence(recorded finish, no regate, no record, no gate run) -> "
                  f"{W.gate_evidence(p, None, None)}")
            if not checks:
                print("  task file on main: no check: line under any Part")
            for part, cmd in checks:
                print(f"  Part {part} check `{cmd}` -> evidential_check {W.evidential_check(cmd, cwd=repo)}")
    main_yaml = subprocess.run(["git", "-C", str(repo), "show", "main:seldon.yaml"], capture_output=True, text=True)
    branch_yaml = subprocess.run(["git", "-C", str(repo), "show", f"{AR009_BRANCH}:seldon.yaml"],
                                 capture_output=True, text=True)
    for name, got in (("main", main_yaml), (AR009_BRANCH, branch_yaml)):
        if got.returncode != 0:
            print(f"seldon.yaml on {name}: unreadable ({got.stderr.strip()})")
            continue
        lines = [ln.strip() for ln in got.stdout.splitlines() if "gate_command" in ln or "gate_record" in ln]
        print(f"seldon.yaml on {name}: " + ("; ".join(lines) if lines else "no gate_command and no gate_record line"))
    test = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", AR009_BRANCH,
                           "tests/test_merge_gate_declared.py"], capture_output=True, text=True)
    print(f"on {AR009_BRANCH}: tests/test_merge_gate_declared.py "
          + ("present" if test.stdout.strip() else "absent"))
    for cmd in ("pytest tests/test_merge_gate_declared.py", "make gate-task",
                "bash scripts/seed_worktree_from_primary.sh && make gate-task"):
        print(f"a check that was not written: `{cmd}` -> evidential_check {W.evidential_check(cmd, cwd=repo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
