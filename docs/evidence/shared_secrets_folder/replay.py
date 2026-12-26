"""SEL-320 step 1: what a default guard over the shared folders would have refused, over recorded worktree sessions.

    PYTHONPATH=. python docs/evidence/shared_secrets_folder/replay.py --days 5 --out /tmp/rows.jsonl

Every tool call of every worktree transcript (subagents' too) goes to `seldon.core.controls.refusal`, once per folder,
with the working directory the call had. All calls, not only those that name a folder: a recursive search of the home
directory reaches the folder without naming it.

It prints counts, project names, program names and rule names. It never prints a transcript's text. `--out` keeps the
position of each refused call (file, line), its programs and the reading of it, and no text either. It opens the
transcripts and nothing under either folder.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from seldon.core import controls as C

FOLDERS = ("~/.secrets", "~/.config/factory")
TRANSCRIPTS = Path.home() / ".claude" / "projects"


def calls(path: Path):
    """`(line number, hook input)` for each tool call in one transcript."""
    with path.open(encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            if '"tool_use"' not in line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            content = (row.get("message") or {}).get("content")
            if row.get("type") != "assistant" or not isinstance(content, list):
                continue
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    yield n, block.get("id"), {"tool_name": block.get("name"), "tool_input": block.get("input") or {},
                                               "cwd": row.get("cwd") or "/"}


def rule(hook: dict, root: str) -> str:
    """Which of the guard's three readings refuses the call: `path` (a word or argument that resolves under the folder),
    `reach` (a recursive program or a glob from above it), or `text` (its spelling somewhere in the text)."""
    ti, cwd = hook["tool_input"], Path(hook["cwd"])
    for key in C._PATH_KEYS:
        v = ti.get(key)
        if isinstance(v, str) and v and C._hit(C._resolve_literal(v, cwd), [root]):
            return "path"
    command = ti.get("command")
    if not isinstance(command, str):
        return "text" if any(s in str(ti.get(k) or "") for k in C._TEXT_KEYS for s in C._spellings(root)) else "reach"
    if any(C._hit(r, [root]) for r in C.command_paths(command, cwd)):
        return "path"
    return "reach" if C._command_reach(command, cwd, [root]) else "text"


def programs(hook: dict, root: str) -> list:
    """The programs of the simple commands that hold the folder's name (all of them when none does); names only."""
    command = hook["tool_input"].get("command")
    if not isinstance(command, str):
        return [hook["tool_name"]]
    named, every = [], []
    for words, _ in C.simple_commands(command, Path(hook["cwd"])):
        program, _args = C._program(words)
        name = program if program and re.fullmatch(r"[\w.+-]{1,30}", program) else "?"
        every.append(name)
        if any(s in w for w in words for s in C._spellings(root)):
            named.append(name)
    return sorted(set(named or every))


def project_of(path: Path) -> str:
    slug = path.relative_to(TRANSCRIPTS).parts[0]
    return slug.split("--claude-worktrees")[0].rsplit("GitHub-", 1)[-1]


def read_one(path: str) -> tuple:
    """One transcript: `(tool of each call by its id, refused rows by call id, errors)`."""
    f, tools, rows, errors = Path(path), {}, [], collections.Counter()
    roots = {name: str(Path(name).expanduser()) for name in FOLDERS}
    for n, uid, hook in calls(f):
        tools[uid] = hook["tool_name"]
        try:
            if not C.refusal(hook, list(roots.values())):
                continue
            hit = [name for name, root in roots.items() if C.refusal(hook, [root])]
        except Exception as exc:        # noqa: BLE001 - counted and printed below
            errors[type(exc).__name__] += 1
            continue
        for name in hit:
            rows.append((uid, {"folder": name, "project": project_of(f), "file": str(f), "line": n,
                               "tool": hook["tool_name"], "rule": rule(hook, roots[name]),
                               "programs": programs(hook, roots[name]),
                               "heredoc": "<<" in str(hook["tool_input"].get("command") or "")}))
    return tools, rows, errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=5)
    ap.add_argument("--until", type=float, default=time.time(), help="epoch seconds; the window ends here")
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=5)
    args = ap.parse_args()
    own = re.sub(r"[^A-Za-z0-9]", "-", str(Path.cwd()))         # this session's own calls are about the folder
    files = [str(f) for f in TRANSCRIPTS.glob("*worktrees*/**/*.jsonl")
             if args.until - args.days * 86400 <= f.stat().st_mtime <= args.until and own not in str(f)]
    seen, rows, errors = {}, {}, collections.Counter()
    with ProcessPoolExecutor(args.jobs) as pool:
        for tools, found, errs in pool.map(read_one, files, chunksize=4):
            seen.update(tools)              # by call id: a resumed session's transcript repeats earlier calls
            rows.update({(uid, r["folder"]): r for uid, r in found})
            errors += errs
    print(f"transcripts: {len(files)}; calls: {len(seen)} (Bash {sum(t == 'Bash' for t in seen.values())}); "
          f"errors in refusal: {dict(errors)}; refused by either folder: {len({uid for uid, _ in rows})}")
    for name in FOLDERS:
        mine = [r for r in rows.values() if r["folder"] == name]
        print(f"\n{name}: {len(mine)} refused, in {len({r['file'] for r in mine})} transcripts")
        for key in ("project", "tool", "rule", "heredoc"):
            print(f"  by {key}: {dict(collections.Counter(r[key] for r in mine).most_common())}")
    if args.out:
        Path(args.out).write_text("".join(json.dumps(r) + "\n" for r in rows.values()), encoding="utf-8")


if __name__ == "__main__":
    main()
