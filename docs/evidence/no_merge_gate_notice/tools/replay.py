"""SEL-232 replay: hypotheses 1 and 2 over ai-readiness-kg's record. Read-only: it reads one event store, task files
and `seldon.yaml` at recorded commits by `git show`, calls this tree's `merge_gate_notice` and `ungated_why`, and
prints JSON lines. It writes nothing in either repository.

Run from this seldon checkout (the tree first on PYTHONPATH):

    PYTHONPATH=. python docs/evidence/no_merge_gate_notice/tools/replay.py <ai-readiness-kg primary checkout>

Hypothesis 1: each task file of AR-004 to AR-010 as registered (its `artifact_created`'s `source_commit`, else the
last commit of the file at or before the registration's timestamp), against ai-readiness-kg main's `dispatch` block, prints the notice for AR-005,
AR-006, AR-007 and AR-009 (4 of 4) and none for AR-004, AR-008 and AR-010 (0 of 3); the four against the block AR-009's
kept branch declares print none (0 of 4).

Hypothesis 2: `ungated_why` over AR-005's and AR-009's recorded finishes (store lines 51109 and 52840).
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D

CODES = ("AR-004", "AR-005", "AR-006", "AR-007", "AR-008", "AR-009", "AR-010")
CLASS = ("AR-005", "AR-006", "AR-007", "AR-009")
PREDICTED_MAIN = {c: c in CLASS for c in CODES}
AR009_BRANCH = "worktree-virtual-zooming-harp"
FINISH_LINES = {"AR-005": 51109, "AR-009": 52840}


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout


def block_at(repo: Path, ref: str) -> dict:
    config = yaml.safe_load(git(repo, "show", f"{ref}:seldon.yaml")) or {}
    return D.load_dispatch_config(repo, copy.deepcopy(config))


def registrations(store: Path) -> dict:
    """`{code: (source_file, source_commit, timestamp)}` from each task's `artifact_created` (the first per code)."""
    out = {}
    with store.open(encoding="utf-8") as fh:
        for line in fh:
            if '"artifact_created"' not in line:
                continue
            e = json.loads(line)
            if e.get("event_type") != "artifact_created":
                continue
            props = (e.get("payload") or {}).get("properties") or {}
            src = str(props.get("source_file") or "")
            for code in CODES:
                if f"_{code}_" in src and not src.endswith("_RESULT.md") and "ADDENDUM" not in src \
                        and code not in out:
                    out[code] = (src, props.get("source_commit"), e.get("timestamp"))
    return out


def text_as_registered(repo: Path, src: str, commit: str | None, at: str) -> tuple:
    """The file as registration read it: the commit registration made (`source_commit`), else the last commit of
    the file at or before the registration's timestamp (a Desktop commit made before it; AR-008's file was committed
    three times in ten minutes and registered after the third)."""
    if not commit:
        commit = git(repo, "log", "-1", "--format=%H", f"--before={at}", "--", src).strip()
    return git(repo, "show", f"{commit}:{src}"), commit


def finish_at(store: Path, n: int) -> dict:
    with store.open(encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            if i == n:
                e = json.loads(line)
                assert e["event_type"] == "dispatch_finished", (n, e["event_type"])
                return e["payload"]
    raise RuntimeError(f"store has no line {n}")


def main(argv: list) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    repo = Path(argv[1]).resolve()
    store = repo / "seldon_events.jsonl"
    main_block = block_at(repo, "main")
    branch_block = block_at(repo, AR009_BRANCH)
    print(json.dumps({"block": "main", "gate_command": main_block.get("gate_command"),
                      "gate_record": bool(main_block.get("gate_record")), "enabled": main_block.get("enabled")}))
    print(json.dumps({"block": AR009_BRANCH, "gate_command": branch_block.get("gate_command"),
                      "gate_record": bool(branch_block.get("gate_record")), "enabled": branch_block.get("enabled")}))
    # The notice is read with dispatch on, as it was when each launched (the stop file, not `enabled`, held the
    # repository between launches).
    main_on = {**main_block, "enabled": True}
    branch_on = {**branch_block, "enabled": True}
    regs = registrations(store)
    for code in CODES:
        if code not in regs:
            print(json.dumps({"hypothesis": 1, "task": code, "error": "no artifact_created found"}))
            continue
        src, commit, at = regs[code]
        text, used = text_as_registered(repo, src, commit, at)
        checks = [cmd for _p, cmd in W.task_checks(text)]
        on_main = W.merge_gate_notice(text, main_on, cwd=repo)
        row = {"hypothesis": 1, "task": code, "source_file": src, "registered_at": at, "commit": used[:12],
               "source_commit_recorded": bool(commit), "checks": checks,
               "predicted_main": PREDICTED_MAIN[code], "actual_main": on_main is not None, "notice": on_main}
        if code in CLASS:
            row["predicted_branch"] = False
            row["actual_branch"] = W.merge_gate_notice(text, branch_on, cwd=repo) is not None
        print(json.dumps(row))
    # AR-008's file was committed three times by its Desktop thread and registered after the first (15:10:14Z commit,
    # 15:10:17Z registration); every version is read, so the notice is seen on the file as registered and on the file
    # its session ran.
    if "AR-008" in regs:
        src = regs["AR-008"][0]
        for line in git(repo, "log", "--reverse", "--format=%H %cI", "--", src).splitlines():
            sha, at = line.split()
            text = git(repo, "show", f"{sha}:{src}")
            notice = W.merge_gate_notice(text, main_on, cwd=repo)
            print(json.dumps({"hypothesis": "1-versions", "task": "AR-008", "commit": sha[:12], "committed_at": at,
                              "checks": [cmd for _p, cmd in W.task_checks(text)], "notice": notice is not None}))
    templates = main_block.get(D.EVIDENCE_COMMANDS_KEY)
    for code, n in FINISH_LINES.items():
        p = finish_at(store, n)
        sg = p.get("stop_gate") or {}
        print(json.dumps({"hypothesis": 2, "task": code, "store_line": n, "checks_run": sg.get("checks_run"),
                          "checks_evidential": sg.get("checks_evidential"),
                          "recorded_why": (p.get("merge") or {}).get("why"),
                          "new_why": W.ungated_why(sg, templates)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
