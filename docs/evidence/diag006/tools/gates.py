"""DIAG-006, read-only. Every `gate_run` record in the nine stores since a time, counted by repository, call
site and tier, with how many were red; the first plan reason of each whole-suite merge-round gate; the red
whole-suite gates' failed files counted across tasks (a file red in two or more tasks' gates is a shared red);
and the records that say the dispatcher itself re-gated a block (SEL-163's `EVENT_MAIN_RED_REGATED`).
Writes stdout only.
    PYTHONPATH=$(pwd -P) /opt/anaconda3/bin/python docs/evidence/diag006/tools/gates.py <since ISO> [<until ISO>]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from seldon.core import gate_plan as GP

ROOT = Path("/Users/brock/GitHub")
REPOS = ["seldon", "squiddy", "hazbrief-mcp", "ai-readiness-kg", "icsp_notebook", "arnold", "aacps-ai-policy",
         "critical-thinking-ai", "factory"]
since = sys.argv[1]
until = sys.argv[2] if len(sys.argv) > 2 else "9999"


def store(root):
    for p in (root / ".git" / "seldon" / "events.jsonl", root / "seldon_events.jsonl"):
        if p.is_file():
            return p


def head(reason):
    return str(reason).split(":")[0].strip() if reason else "none"


print(f"window: {since} to {until}")
tot = Counter()
for repo in REPOS:
    p = store(ROOT / repo)
    if p is None:
        print(f"{repo}: no store")
        continue
    by = Counter()
    red = Counter()
    why_full = Counter()
    why_full_red = Counter()
    files = defaultdict(set)
    regated = []
    blocks = 0
    for line in p.open(encoding="utf-8", errors="replace"):
        if '"gate_run"' not in line and "regate" not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get("timestamp") or ""
        if not (since <= t < until):
            continue
        pl = e.get("payload") or {}
        et = e.get("event_type")
        if et == GP.EVENT_MAIN_RED_REGATED:
            regated.append((t[:19], (pl.get("task_id") or "")[:8], pl.get("class") or pl.get("red_class")))
        if et == "dispatch_finished" and (pl.get("merge") or {}).get("reason") == "regate_red":
            blocks += 1
        if et != GP.EVENT_GATE_RUN:
            continue
        k = (pl.get("call_site") or "?", pl.get("tier") or "?")
        by[k] += 1
        isred = pl.get("outcome") != "pass"
        if isred:
            red[k] += 1
        if pl.get("tier") == "full":
            reasons = pl.get("reasons") or [pl.get("reason")]
            heads = sorted({head(r) for r in reasons})
            # what made it whole, leaving out the consequence `requested` when another reason stands beside it
            causes = [h for h in heads if h != "requested"] or heads
            key = "+".join(causes)
            why_full[key] += 1
            if isred:
                why_full_red[key] += 1
                for f in pl.get("failed_files") or []:
                    files[f].add((pl.get("task_id") or "")[:8])
    if not by:
        print(f"{repo}: no gate_run record in the window; regate_red blocks {blocks}")
        continue
    print(f"\n{repo}: regate_red blocks {blocks}; dispatcher re-gates on record ({GP.EVENT_MAIN_RED_REGATED}): "
          f"{len(regated)} {regated[:6]}")
    for k in sorted(by):
        print(f"   {k[0]:<14} {k[1]:<8} gates {by[k]:>5}  red {red[k]:>4}  ({100 * red[k] / by[k]:.1f}%)")
        tot[(k[1], "n")] += by[k]
        tot[(k[1], "red")] += red[k]
    print("   whole-suite gates by what made them whole (red of all):")
    for k, n in why_full.most_common():
        print(f"      {k:<60} {why_full_red[k]:>3} of {n}")
    shared = sorted(((len(v), f) for f, v in files.items() if len(v) >= 2), reverse=True)
    print(f"   failed files of red whole-suite gates: {len(files)}; red in two or more tasks' gates: {len(shared)}")
    for n, f in shared[:14]:
        print(f"      {n} tasks: {f}")
print("\nall repositories, by tier:")
for tier in sorted({k[0] for k in tot}):
    n, r = tot[(tier, "n")], tot[(tier, "red")]
    print(f"   {tier:<8} gates {n:>5} red {r:>4} ({100 * r / n:.1f}%)")
