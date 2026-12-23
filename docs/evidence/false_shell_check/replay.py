"""SEL-278 item 4: AD-038-R4's reading, before and after the change, over every recorded check row. Read only.

usage: PYTHONPATH=. python docs/evidence/false_shell_check/replay.py <directory holding the repositories>

A row records its exit, its tail and the old reading's `missing`, not which files were there. So:
- a passing row is returned by `read_missing_files` before any file is looked for;
- a plain row's new names are a subset of the old ones, so its new `missing` is the old one less any word no longer
  read as a path;
- a shell row's files are printed for a person to settle from its tail and its repository's history.
"""
import glob
import json
import os
import shlex
import sys
from collections import Counter

from seldon.core import stations as S

KINDS = ("stop_gate", "dispatch_regated", S.EVENT_FIRST_ARTICLE_PASS, S.EVENT_SESSION_STOP, S.EVENT_HUDDLE)


def rows(root):
    for d in sorted(glob.glob(os.path.join(root, "*"))):
        for rel in ("seldon_events.jsonl", os.path.join(".git", "seldon", "events.jsonl")):
            path = os.path.join(d, rel)
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                for n, line in enumerate(f, 1):
                    if not any(f'"{k}"' in line for k in KINDS):
                        continue
                    try:
                        e = json.loads(line)
                    except ValueError:
                        yield os.path.basename(d), n, None, None, None
                        continue
                    kind, p = e.get("event_type"), e.get("payload") or {}
                    if kind == "stop_gate":
                        checks = [c for part in p.get("parts") or [] for c in part.get("checks") or []]
                    elif kind == "dispatch_regated":
                        checks = p.get("checks") or []
                    elif kind in KINDS and isinstance(p.get("check"), dict) and p.get("loop"):
                        kind, checks = "first_article", [p["check"]]
                    else:
                        continue
                    for c in checks:
                        yield os.path.basename(d), n, kind, p, c


def main():
    count, plain, shell, unparsed = Counter(), [], [], Counter()
    for repo, n, kind, p, c in rows(sys.argv[1]):
        if kind is None:
            unparsed[repo] += 1
            continue
        command = c.get("command") or ""
        try:
            is_shell = S._shell_script_index(shlex.split(command)) is not None
        except ValueError:
            is_shell = False
        outcome, form = c.get("outcome"), "shell" if is_shell else "plain"
        if outcome == "pass":
            same = S.read_missing_files(c, command, "/nonexistent", None) is c
            count[(kind, form, "pass", "same" if same else "CHANGED")] += 1
            continue
        names, old = S.named_paths(command), c.get("missing") or []
        where = f"{repo}:{n} {kind} task {str(p.get('task_id'))[:8]} exit {c.get('exit')}"
        if is_shell:
            count[(kind, form, outcome, "look")] += 1
            shell.append((where, outcome, c.get("limit_reason"), names, (c.get("tail") or "")[-120:], command))
            continue
        limit = bool(c.get("timed_out") and old)
        new = [] if limit else [m for m in old if m in names]
        same = new == old
        count[(kind, form, outcome, "same" if same else "CHANGED")] += 1
        if not same:
            base = "fail" if limit else S._outcome_of(c.get("exit"), c.get("tail") or "")
            plain.append((where, outcome, "unrunnable" if new else base, old, new, command))
    for k, v in sorted(count.items(), key=str):
        print(v, *k)
    print("unparsed lines naming one of these events:", dict(unparsed) or "none")
    print("\nplain rows that read differently:", len(plain))
    for r in plain:
        print(" ", *r, sep=" | ")
    print("\nshell rows that did not pass:", len(shell))
    for r in shell:
        print(" ", *r, sep=" | ")


if __name__ == "__main__":
    main()
