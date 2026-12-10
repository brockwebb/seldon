"""SEL-225 evidence: where the `return` class's rows come from, and the returns still recorded under a prefix.

Input: `seldon qc spend-points --rows` (this worktree's code) saved to the path given as argv[1]. Prints, for rows
classed `return`, the count by `source` (recorded at the finish, or reconstructed now by `stations.finish_spend`) and
by repository, their median actual; and the rows whose task file carries a `**Returns:**` header but whose recorded
class is a prefix (finishes recorded from 2026-12-06 under the old rule, which keep the class they were recorded under).
Zero model calls.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
sys.path.insert(0, str(root))
from seldon.config import load_project_config  # noqa: E402
from seldon.core import recall_audit as RA  # noqa: E402
from seldon.core import stations as ST  # noqa: E402

rows = [json.loads(ln) for ln in open(sys.argv[1]) if ln.startswith("{")]
repos = RA.registered_repositories(root, load_project_config(root))


def median(v):
    v = sorted(v)
    return v[max(1, math.ceil(0.5 * len(v))) - 1] if v else None


def text_of(r):
    p = Path(repos.get(r["repository"], "")) / (r.get("source_file") or "")
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


used = [r for r in rows if r.get("ratio")]
ret = [r for r in used if r["class"] == "return"]
print("rows", len(rows), "with a ratio", len(used))
print("class return:", len(ret), "by source", dict(Counter(r["source"] for r in ret)),
      "by repository", dict(Counter(r["repository"] for r in ret)))
print("  median actual", median([r["actual"] for r in ret]), "median estimate", median([r["estimate"] for r in ret]))
missed = [r for r in used if r["class"] != "return" and ST.task_class(text_of(r), r.get("source_file")) == "return"]
print("returns recorded under a prefix (kept as recorded):", len(missed),
      "by class", dict(Counter(r["class"] for r in missed)),
      "median actual", median([r["actual"] for r in missed]))
both = ret + missed
print("all returns:", len(both), "median actual", median([r["actual"] for r in both]))
