"""DIAG-010 evidence (copied unchanged in what it reads from docs/evidence/diag007/tools).

DIAG-007 evidence tool: a repository's passes between two times, one line each.

Read-only. Usage:

    python docs/evidence/diag010/tools/show_passes.py <checkout> <from ISO Z> <to ISO Z> [--lines]

Per pass: fire time, seconds to the next fire, what it launched (task codes; `fg` in the pass's foreground, `sup`
under a supervisor), and the flags episodes.py reads (a stop, b scheduled gate, t release trial's gate, d refused
whole for a lease, n nothing eligible or launched), with the refusal's holder. `--lines` also prints the pass's
lines that are not housekeeping (seal, push, sweep, record, notify, removing).
"""
import glob
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import episodes as E  # noqa: E402

HOUSE = re.compile(r"^(seal|push|sweep|record|notify|removing|recall|undeclared writes)\b")


def main() -> int:
    repo, a, b = Path(sys.argv[1]), E.ts(sys.argv[2]), E.ts(sys.argv[3])
    tasks, _ = E.read_tasks(repo)
    passes, _ = E.read_passes(repo, tasks)
    code = lambda i: tasks.get(i, {}).get("code", i)  # noqa: E731
    for p in passes:
        if not (a <= p["at"] <= b):
            continue
        gap = f"{(p['next'] - p['at']).total_seconds():.0f}" if p["next"] else "-"
        did = [f"fg {code(i)}" for i in p["fg"]] + [f"sup {code(i)}" for i in p["bg"]] \
            + [f"lane-beside {code(i)}" for i in p["lane_beside"]]
        ref = f" refused {p['refused'][0]}: {p['refused'][1]} task {p['refused'][2]} phase {p['refused'][3]}" \
            if p["refused"] else ""
        print(f"{E.iso(p['at'])} +{gap:>5}s flags[{''.join(sorted(p['flags']))}]"
              f"{' nothing' if p['nothing'] else ''}{' lane-only' if p['lane_only'] else ''} "
              f"{'; '.join(did) or '-'}{ref}{f' sched {p['sched_s']} s' if p['sched_s'] else ''} rc={p['rc']}")
    if "--lines" in sys.argv:
        files = sorted(glob.glob(str(repo / "logs/dispatch/*_dispatch.*.log"))) + sorted(glob.glob(str(repo / "logs/*_dispatch.log")))
        on = False
        for f in files:
            for ln in Path(f).read_text(errors="replace").splitlines():
                m = E.HEADER_RE.match(ln)
                if m:
                    on = a <= E.ts(m.group(1)) <= b
                if on and not HOUSE.match(ln):
                    print("   | " + ln[:230])
    return 0


if __name__ == "__main__":
    sys.exit(main())
