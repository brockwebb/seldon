"""SEL-171 Part B step 4: SEL-169's 7 days of merges, planned again by the built planner (`gate_plan.plan`).

Usage: python replay_built.py <worktree> <scratch dir> <out .json>

The merges are exactly SEL-169's (`docs/evidence/sel163/data/replay_v2.json.gz`: main's fast-forwards since
2026-11-29T13:00, each with the commit before it as its base). For each, a shared clone of the worktree is checked out
at the merge's commit and `gate_plan.plan(tree, gcfg, base=<the commit before>)` is called with the worktree's
`seldon.yaml` gate block, the one this task switches on. No test is run.

One thing is NOT as the gate does it, on purpose, and it is the same counterfactual SEL-169's reading C made: every
merge is planned against the one table recorded on 5c86077, a later commit than every merge, and the table's
staleness checks are switched off here (`gate_reach.load` is replaced in this process only). In the gate, R38's rebuild
keeps the table current instead; a replay of last week cannot rebuild it for each day. So this measures what the
planner selects from a current table, not how often a stale table would make plans full.

Seconds are per test file, the sum of its test cases' times in the gate's whole-suite junit of 2026-12-06 (SEL-169's,
`data/per_file_seconds.json`): a plan's share of test-seconds is beside the same share under SEL-169's reading C.
"""
from __future__ import annotations

import gzip
import json
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

WT = Path(sys.argv[1]).resolve()
SCRATCH = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3])
sys.path.insert(0, str(WT))
from seldon.core import gate_plan as GP  # noqa: E402
from seldon.core import gate_reach as GR  # noqa: E402

EV = WT / "docs" / "evidence"
OLD = json.load(gzip.open(EV / "sel163" / "data" / "replay_v2.json.gz", "rt", encoding="utf-8"))
SECS = json.loads((EV / "sel171" / "data" / "per_file_seconds.json").read_text(encoding="utf-8"))


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git {args}: {r.stderr}")
    return r.stdout.strip()


def main() -> int:
    doc = yaml.safe_load((WT / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    gcfg = GP.load_gate_config(doc["gate"], doc["gate_command"])
    table = GR.read_table(WT / gcfg["coverage_map"]["table"])
    # The counterfactual of the docstring: a current table for every merge.
    GR.load = lambda tree, cmap, fork: (table, [])
    per = SECS["per_file"]
    total = sum(per.values())
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    git(WT, "clone", "-q", "--shared", "--no-checkout", str(WT), str(SCRATCH))
    rows = []
    for m in OLD["merges"]:
        git(SCRATCH, "checkout", "-q", "--detach", m["commit"])
        p = GP.plan(SCRATCH, gcfg, base=m["base"], gate_command=doc["gate_command"], events=[], branch=m["branch"])
        files = sorted(per) if p["tier"] == GP.TIER_FULL else p["tests"]
        secs = sum(per.get(f, 0.0) for f in files)
        rows.append({"commit": m["commit"], "base": m["base"], "when": m["when"], "branch": m["branch"],
                     "code": m["code"], "tier": p["tier"], "reason": p["reason"], "reasons": p["reasons"],
                     "files_selected": len(files), "test_seconds": round(secs, 1),
                     "share_seconds": round(secs / total, 4), "widened": p.get("reach", {}).get("widened", []),
                     "not_in_table": p["always"].get("not_in_table", []),
                     "by": sorted({b for i in p.get("reach", {}).get("paths", {}).values() for b in i["by"]}),
                     "c_full": m["c_full"], "c_share_seconds": m["c_share_seconds"],
                     "c_files_selected": m["c_files_selected"],
                     # Why the two differ, per merge: what each selected that the other did not, and which of C's
                     # files did not exist at the merge (C counted the table's test files; the planner the tree's).
                     "selected": p["tests"] if p["tier"] == GP.TIER_SCOPED else [],
                     "only_c": sorted(set(m["c_selected"]) - set(p["tests"])) if not (m["c_full"] or
                                                                                     p["tier"] == GP.TIER_FULL) else [],
                     "only_built": sorted(set(p["tests"]) - set(m["c_selected"])) if not (
                         m["c_full"] or p["tier"] == GP.TIER_FULL) else [],
                     "c_absent_at_merge": sorted(f for f in m["c_selected"] if not (SCRATCH / f).is_file())})
    code = [r for r in rows if r["code"]]
    sh = sorted(r["share_seconds"] for r in code)
    full = [r for r in code if r["tier"] == GP.TIER_FULL]
    forced_by = Counter(x.split(":", 1)[0] + ": " + x.split(":", 1)[1].strip() for r in full for x in r["reasons"])
    diff = [r for r in code if abs(r["share_seconds"] - (1.0 if r["c_full"] else r["c_share_seconds"])) > 0.005
            or (r["tier"] == GP.TIER_FULL) != r["c_full"]]
    summary = {"merges": len(rows), "code_merges": len(code), "suite_test_seconds": round(total, 1),
               "junit_wall_s": SECS["junit_wall_s"], "plans_full": len(full), "plans_selected": len(code) - len(full),
               "full_by_reason": dict(forced_by), "median_share": statistics.median(sh), "worst_share": max(sh),
               "mean_share": round(statistics.mean(sh), 4), "over_half": sum(x > 0.5 for x in sh),
               "le10": sum(x <= 0.1 for x in sh),
               "week_test_seconds_whole": round(total * len(code), 1),
               "week_test_seconds_planned": round(sum(r["test_seconds"] for r in code), 1),
               "week_test_seconds_saved": round(total * len(code) - sum(r["test_seconds"] for r in code), 1),
               "c_median_share": statistics.median(1.0 if r["c_full"] else r["c_share_seconds"] for r in code),
               "c_mean_share": round(statistics.mean(1.0 if r["c_full"] else r["c_share_seconds"] for r in code), 4),
               "c_plans_full": sum(r["c_full"] for r in code), "differ_from_c": len(diff),
               "table_commit": table.commit, "worktree_head": git(WT, "rev-parse", "HEAD")}
    OUT.write_text(json.dumps({"summary": summary, "merges": rows}, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
