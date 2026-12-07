"""SEL-174R experiment input: SEL-169's seeds planned by the built planner against the current reach table, with each
plan's selected test files kept (SEL-171's `seed_check.py` keeps only the counts).

Usage: python seed_plans.py <worktree> <scratch dir> <out .json>

Method: SEL-171's `seed_check.py`, unchanged in substance (a shared clone; branch `base` is the table's own commit plus
one commit adding the table; each seed written by SEL-169's `seeds._apply_one` on a branch from `base` and planned with
`gate_plan.plan` and this worktree's `seldon.yaml` gate block). The failing files per seed are the current tree's, as
ADDENDUM 03 asks: SEL-169's judging (`docs/evidence/sel163/data/seeds_judged.json`) for every seed but S16, and for
S16 `test_sel034` plus the seven files SEL-172 found red reproducibly with S16 alone on (ADDENDUM 03 option (b); the
four load-only files are listed apart and counted in neither column). Nothing is run but git and the planner: tokens 0.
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
#: ADDENDUM 03 item 1 option (b), from SEL-172's RESULT step 4 and docs/evidence/sel172/data/experiment.md.
S16_FAILING = ["tests/test_sel034_terminal_task_stops_session.py", "tests/test_disp002_breaker.py",
               "tests/test_dispatch_parallel_held.py", "tests/test_sel040_interrupted_session_resumed.py",
               "tests/test_sel111_completion_reads_the_merged_launch.py", "tests/test_sel111_return_closes_at_merge.py",
               "tests/test_sel114_supervisor_lost.py", "tests/test_sel127_release_pass.py"]
#: ADDENDUM 03 item 2: red only in a loaded `-n 6` run; load-sensitive (Luo 2014), not catches.
S16_LOAD_ONLY = ["tests/test_dispatch_notify.py", "tests/test_sel013r_answers_files_its_return.py",
                 "tests/test_sel042_stopped_session_never_merges.py",
                 "tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py"]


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
    git(SCRATCH, "config", "user.email", "sel174@seed.plans")
    git(SCRATCH, "config", "user.name", "sel174 seed plans")
    dest = SCRATCH / cmap["table"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(WT / cmap["table"], dest)
    git(SCRATCH, "add", "-f", cmap["table"])
    git(SCRATCH, "commit", "-q", "--allow-empty", "-m", "the reach table")
    rows = {}
    for sid, s in SEEDS.SEEDS.items():
        git(SCRATCH, "checkout", "-q", "-B", "seed", "base")
        SEEDS._apply_one(SCRATCH, s)
        git(SCRATCH, "commit", "-qam", f"seed {sid}")
        p = GP.plan(SCRATCH, gcfg, base="base", gate_command=doc["gate_command"], events=[], branch="seed")
        j = JUDGED.get(sid) or {}
        failing = S16_FAILING if sid == "S16" else sorted(set(j.get("caught") or []) | set(j.get("misses") or []))
        selected = sorted(table.units) if p["tier"] == GP.TIER_FULL else p["tests"]
        rows[sid] = {"path": s["path"], "kind": s["kind"], "void": bool(j.get("void")), "tier": p["tier"],
                     "reason": p["reason"], "selected": selected, "always": p["always"],
                     "change_set": p["change_set"], "failing": failing,
                     "missed_by_selection": [f for f in failing if f not in selected],
                     "load_only": S16_LOAD_ONLY if sid == "S16" else []}
        print(f"{sid} {p['tier']:6} selected {len(selected):3} failing {len(failing):3} "
              f"missed {len(rows[sid]['missed_by_selection'])}", flush=True)
    OUT.write_text(json.dumps({"table": cmap["table"], "table_commit": table.commit,
                               "worktree_head": git(WT, "rev-parse", "HEAD"), "seeds": rows},
                              indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
