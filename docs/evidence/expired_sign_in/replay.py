"""How many finishes does SEL-286's rule class differently? Every kept dispatch log of every repository, old code
against new.

A session's segment runs from its `=== ` header to its `EXIT=` line, as the finish reads it (`_segment`). Each segment
that did not exit 0, and each that holds the CLI's `authentication_failed` mark whatever its exit, is classified by
`interruption.classify` as it was at <base> and as it is now, twice:

- upper bound: the RESULT is taken as absent, no stop, no Stop gate, and the host as having slept. Whatever the new
  rule could ever class differently differs here;
- the host's own record: the same with the real power log (<power log>, the output of `pmset -g log`), where it still
  covers the session.

A segment is reported when `interrupted`, `evidence` or `undecided` differs.

Usage: PYTHONPATH=. python docs/evidence/expired_sign_in/replay.py <base commit> <GitHub dir> <power log>
"""
import subprocess
import sys
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from seldon.core import interruption as NEW

GATE = {"passed": True, "verdict": None, "runs": 0}
SLEPT = {"read": True, "sleeps": [{"at": "assumed", "what": "assumed"}], "error": None}
KEYS = ("interrupted", "evidence", "undecided")


def load_old(base: str):
    src = subprocess.run(["git", "show", f"{base}:seldon/core/interruption.py"], capture_output=True, text=True,
                         check=True).stdout
    mod = types.ModuleType("old_interruption")
    exec(compile(src, "old_interruption.py", "exec"), mod.__dict__)
    return mod


def segments(path: Path):
    head, lines = None, []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith("=== "):
            head, lines = ln[4:24], []
        elif ln.startswith("EXIT="):
            if head:
                yield head, ln[5:].strip(), lines
            head, lines = None, []
        elif head and ln.startswith("{"):
            lines.append(ln)


def one(args):
    path, base, power = args
    old, out, n, read = load_old(base), [], 0, 0
    settings = NEW.load_settings({"host_sleep_command": ["cat", power]})
    for head, code, lines in segments(path):
        n += 1
        marked = any('"authentication_failed"' in ln for ln in lines)
        if code == "0" and not marked:
            continue
        read += 1
        kw = dict(lines=lines, exit_code=int(code) if code.lstrip("-").isdigit() else 1, result_committed=False,
                  gate=GATE, stopped=[], settings=settings)
        got = {}
        for name, sleeps in (("assumed asleep", lambda s, e: SLEPT),
                             ("power log", lambda s, e: NEW.host_sleeps(settings, s, e))):
            a, b = (m.classify(**kw, sleeps=sleeps) for m in (old, NEW))
            if any(a[k] != b[k] for k in KEYS):
                got[name] = tuple({k: r[k] for k in KEYS} for r in (a, b))
        if marked or got:
            out.append((path.parts[path.parts.index("logs") - 1], path.name[:60], head, code, got))
    return n, read, out


def main(base: str, root: Path, power: str) -> None:
    logs = [p for p in sorted(root.glob("*/logs/dispatch/*.log")) if not p.name.endswith(".gate.log")]
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(one, [(p, base, power) for p in logs], chunksize=20))
    print(f"{len(logs)} session logs in {len({p.parents[2] for p in logs})} repositories; "
          f"{sum(r[0] for r in res)} sessions, {sum(r[1] for r in res)} read by both versions")
    changed = {k: 0 for k in ("assumed asleep", "power log")}
    for r in res:
        for repo, name, head, code, got in r[2]:
            print(f"\n{repo} {name}\n  launched {head} exit {code}: "
                  + ("differs" if got else "holds the mark, classed as before"))
            for k, (a, b) in got.items():
                changed[k] += a["interrupted"] != b["interrupted"]
                print(f"  [{k}] before {a}\n  [{k}] after  {b}")
    print(f"\nfinishes whose class changes: {changed}")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), sys.argv[3])
