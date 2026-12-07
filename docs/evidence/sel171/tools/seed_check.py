"""SEL-171 Part B step 3: R30's seed check, run again on the built planner before seldon switches the table on.

Usage: python seed_check.py <worktree> <scratch dir> <out .json>

The seeds are SEL-169's (`docs/evidence/sel163/tools/seeds.yaml`), each written by SEL-169's own `seeds._apply_one`;
the test files each seed breaks are SEL-169's whole-suite judging (`docs/evidence/sel163/data/seeds_judged.json`:
`caught` and `misses` together, each confirmed by a re-run with that seed alone). Nothing is run here but git and the
planner: a seed is a change, and the question is whether `gate_plan.plan` selects every test file the seed breaks.

Method:
- a shared clone of the worktree in `<scratch>`; branch `base` is the table's own commit (5c86077, where the seeds were
  judged) plus one commit adding the table, so the staleness checks run as they would on a real branch;
- for each seed, branch `seed` from `base`, the seed written in, committed (hooks off), and planned against `base`
  with the worktree's `seldon.yaml` gate block (the one being switched on);
- a MISS is a judged failing file the plan did not select. A full plan selects everything and is reported as full,
  with its reason. A void seed (broke no test in SEL-169's runs) says nothing and is listed apart.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

WT = Path(sys.argv[1]).resolve()
SCRATCH = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3])
sys.path.insert(0, str(WT))
sys.path.insert(0, str(WT / "docs" / "evidence" / "sel163" / "tools"))
import seeds as SEEDS  # noqa: E402  (SEL-169's tool: the seed edits, unchanged)
from seldon.core import gate_plan as GP  # noqa: E402
from seldon.core import gate_reach as GR  # noqa: E402

JUDGED = json.loads((WT / "docs/evidence/sel163/data/seeds_judged.json").read_text(encoding="utf-8"))


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git {args}: {r.stderr}")
    return r.stdout.strip()


def main() -> int:
    doc = yaml.safe_load((WT / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    gcfg = GP.load_gate_config(doc["gate"], doc["gate_command"])
    cmap = gcfg["coverage_map"]
    table = GR.read_table(WT / cmap["table"])
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    git(WT, "clone", "-q", "--shared", "--no-checkout", str(WT), str(SCRATCH))
    git(SCRATCH, "checkout", "-q", "-B", "base", table.commit)
    git(SCRATCH, "config", "user.email", "sel171@seed.check")
    git(SCRATCH, "config", "user.name", "sel171 seed check")
    dest = SCRATCH / cmap["table"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(WT / cmap["table"], dest)
    git(SCRATCH, "add", cmap["table"])
    git(SCRATCH, "commit", "-q", "-m", "the reach table")
    rows = {}
    for sid, s in SEEDS.SEEDS.items():
        git(SCRATCH, "checkout", "-q", "-B", "seed", "base")
        SEEDS._apply_one(SCRATCH, s)
        git(SCRATCH, "commit", "-qam", f"seed {sid}")
        p = GP.plan(SCRATCH, gcfg, base="base", gate_command=doc["gate_command"], events=[], branch="seed")
        j = JUDGED.get(sid) or {}
        failing = sorted(set(j.get("caught") or []) | set(j.get("misses") or []))
        selected = set(p["tests"]) if p["tier"] == GP.TIER_SCOPED else None
        missed = [] if selected is None else [f for f in failing if f not in selected]
        rows[sid] = {"path": s["path"], "kind": s["kind"], "void": bool(j.get("void")), "tier": p["tier"],
                     "reason": p["reason"], "reasons": p["reasons"], "selected": len(p["tests"]),
                     "files_total": p["files_total"], "failing": failing, "missed": missed,
                     "by": (p.get("reach") or {}).get("paths", {}).get(s["path"], {}).get("by"),
                     "widened": (p.get("reach") or {}).get("widened")}
        print(f"{sid} {p['tier']:6} selected {len(p['tests']):3} failing {len(failing):3} missed {len(missed)} "
              f"{'VOID' if j.get('void') else ''} {p['reason'][:80]}", flush=True)
    real = {k: v for k, v in rows.items() if not v["void"]}
    caught = [k for k, v in real.items() if not v["missed"]]
    summary = {"seeds": len(rows), "real": len(real), "caught": len(caught),
               "missed_files": sum(len(v["missed"]) for v in real.values()),
               "full_plans": sorted(k for k, v in rows.items() if v["tier"] == GP.TIER_FULL),
               "table_commit": table.commit, "worktree_head": git(WT, "rev-parse", "HEAD")}
    OUT.write_text(json.dumps({"summary": summary, "seeds": rows}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary))
    return 0 if summary["missed_files"] == 0 and len(caught) == len(real) else 1


if __name__ == "__main__":
    sys.exit(main())
