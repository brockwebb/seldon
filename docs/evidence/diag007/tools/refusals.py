"""DIAG-007 evidence tool: factory's passes refused whole, by the holder and phase the refusal named, per day.

Read-only. Usage: python docs/evidence/diag007/tools/refusals.py <factory checkout> <since ISO Z>
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import episodes as E  # noqa: E402


def main() -> int:
    repo, since = Path(sys.argv[1]), E.ts(sys.argv[2])
    tasks, _ = E.read_tasks(repo)
    passes, _ = E.read_passes(repo, tasks)
    win = [p for p in passes if p["at"] >= since]
    by, days = Counter(), {}
    for p in win:
        d = E.iso(p["at"])[:10]
        days.setdefault(d, Counter())["passes"] += 1
        if p["refused"]:
            reason, holder, task, phase = p["refused"]
            k = f"{reason}: {holder or '-'}, phase {phase or '-'}, {'a task named' if task not in ('', 'none') else 'no task'}"
            by[k] += 1
            days[d][f"{holder or reason} {phase}".strip()] += 1
    print(f"passes since {E.iso(since)}: {len(win)}; refused whole: {sum(by.values())}\n")
    print("| the refusal named | passes |")
    print("|---|---|")
    for k, n in by.most_common():
        print(f"| {k} | {n} |")
    print("\n| day | passes | refused whole, by holder and phase |")
    print("|---|---|---|")
    for d in sorted(days):
        c = days[d]
        print(f"| {d} | {c['passes']} | {', '.join(f'{k} {n}' for k, n in c.items() if k != 'passes') or '-'} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
