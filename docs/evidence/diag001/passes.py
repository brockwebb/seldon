"""DIAG-001 (read-only): a compact timeline of one repository's dispatcher passes from its pass logs.

usage: passes.py <repo path> [--since ISO] [--until ISO] [--only-exclusive] [--raw]
Each pass is one line: time, headline (launched / nothing launched ...), then its `waits (...)` lines in short.
"""
import glob
import re
import sys
from pathlib import Path

HEAD = re.compile(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \| seldon-dispatch fire")
WAIT = re.compile(r"^\s+([0-9a-f]{8}) waits \(([a-z_]+)\) on ([0-9a-f, ]+?)(?::|\s\s|$)")


def read(repo: Path):
    files = sorted(glob.glob(str(repo / "logs/dispatch/seldon_dispatch.*.log"))) + [str(repo / "logs/seldon_dispatch.log")]
    passes, cur = [], None
    for f in files:
        try:
            lines = Path(f).read_text(errors="replace").splitlines()
        except OSError as exc:
            print(f"UNREADABLE {f}: {exc}", file=sys.stderr)
            continue
        for n, line in enumerate(lines, 1):
            m = HEAD.match(line)
            if m:
                cur = {"at": m.group(1), "file": Path(f).name, "line": n, "body": [], "rc": None}
                passes.append(cur)
                continue
            if cur is None:
                continue
            if line.startswith("=== rc="):
                cur["rc"] = line[7:].strip()
                continue
            if line.startswith("sweep: kept"):
                continue
            cur["body"].append(line)
    return passes


def main():
    args = sys.argv[1:]
    repo = Path(args[0])
    since = args[args.index("--since") + 1] if "--since" in args else ""
    until = args[args.index("--until") + 1] if "--until" in args else "9"
    only = "--only-exclusive" in args
    raw = "--raw" in args
    for p in read(repo):
        if not (since <= p["at"] <= until):
            continue
        waits = [WAIT.match(b) for b in p["body"]]
        waits = [(m.group(1), m.group(2), m.group(3).strip()) for m in waits if m]
        excl = [w for w in waits if w[1].startswith("exclusive")]
        if only and not excl:
            continue
        heads = [b for b in p["body"] if b and not b.startswith(" ")]
        print(f"{p['at']} {p['file']}:{p['line']} rc={p['rc']} | " + " || ".join(h[:230] for h in heads))
        if raw:
            for b in p["body"]:
                if b.startswith(" "):
                    print("      " + b[:260])
        else:
            for w in waits:
                print(f"      {w[0]} waits ({w[1]}) on {w[2]}")


if __name__ == "__main__":
    main()
