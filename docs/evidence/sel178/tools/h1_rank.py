"""SEL-180 (Part A of SEL-178R): rank H1's fixed questions on the prior-art internal arm, today and with a widened
include, without changing seldon.yaml and without a model call.

For each include variant the `prior_art` block is read from seldon.yaml and only `internal.default_include` is
replaced, in memory; every other setting (roots, suffixes, size limit, BM25 parameters) is the one in the file.
A question's rank is the 1-based position, among the internal arm's hits ranked over every root together, of the
first hit lying in one of its answering files; `None` when no hit does. Roots that set their own `include`
(wintermute, workbench-audit) keep it, as the arm does.

Nothing is written to any query log: this is a measurement over the arm's own functions
(`seldon.core.prior_art.settings`, `Internal.search`), not a search a design note cites.

Usage (from the repository root):
    python docs/evidence/sel178/tools/h1_rank.py docs/evidence/sel178/h1_questions.yaml [--out FILE.json]
"""
from __future__ import annotations

import argparse
import copy
import fnmatch
import json
import sys
import time
from pathlib import Path

import yaml

from seldon.core import prior_art as PA

#: The variants measured. TODAY is read from seldon.yaml at run time, never copied here.
WIDENINGS = {
    # The three paths SEL-180's "Observed" item 2 names as left out.
    "W1_named": ["cc_tasks/**", "docs/after_action/**", "docs/evidence/**"],
    # Every tracked text under docs/ and cc_tasks/, plus a top-level decision log (factory keeps decisions.md there).
    "W2_all_docs": ["cc_tasks/**", "docs/**", "decisions.md"],
}
#: A separate tier: ONLY these paths, searched and ranked on their own (its own BM25 statistics), to be printed beside
#: today's tier rather than merged into it. Added after the control (`h1_control.py`) showed a merged widening pushes
#: 7 of 20 passing questions out of the top 5. A question counts as answered by "T1" when today's tier OR this tier
#: holds its answer in its own top 5.
TIERS = {
    "T1_record_tier": ["cc_tasks/**", "docs/after_action/**", "docs/evidence/**"],
}
TOP_K = 5


def variant_settings(project_dir: Path, config: dict, extra: list[str] | None, replace: bool = False):
    cfg = copy.deepcopy(config)
    if extra:
        inc = list(cfg["prior_art"]["internal"]["default_include"])
        cfg["prior_art"]["internal"]["default_include"] = (list(extra) if replace
                                                           else inc + [g for g in extra if g not in inc])
    return PA.settings(project_dir, cfg)


def answered_at(hits: list, answers: list[str]) -> int | None:
    pats = [a.split(":", 1) for a in answers]
    for i, h in enumerate(hits, 1):
        for repo, glob in pats:
            if h.root == repo and fnmatch.fnmatch(h.path, glob):
                return i
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("questions")
    ap.add_argument("--out")
    a = ap.parse_args()
    project_dir = Path.cwd()
    config = yaml.safe_load((project_dir / "seldon.yaml").read_text())
    qs = [q for q in yaml.safe_load(Path(a.questions).read_text())["questions"] if not q.get("withdrawn")]
    out: dict = {"top_k": TOP_K, "n": len(qs), "variants": {}}
    variants = ([("today", None, False)] + [(n, g, False) for n, g in WIDENINGS.items()]
                + [(n, g, True) for n, g in TIERS.items()])
    for name, extra, replace in variants:
        s = variant_settings(project_dir, config, extra, replace)
        arm = PA.Internal(s)
        t0 = time.time()
        rows, files = [], {}
        for q in qs:
            t1 = time.time()
            res = arm.search(q["query"])
            files = {k: v["files"] for k, v in res["corpora"].items()}
            rows.append({"id": q["id"], "rank": answered_at(res["hits"], q["answers"]),
                         "hits": len(res["hits"]), "seconds": round(time.time() - t1, 3)})
        hit = sum(1 for r in rows if r["rank"] is not None and r["rank"] <= TOP_K)
        out["variants"][name] = {"include_added" if not replace else "include_only": extra or [],
                                 "answered_top_k": hit,
                                 "rate": round(hit / len(qs), 3), "files_per_root": files,
                                 "files_total": sum(files.values()),
                                 "seconds_total": round(time.time() - t0, 1), "rows": rows}
        print(f"{name:12s} answered in top {TOP_K}: {hit}/{len(qs)}  files {sum(files.values())}  "
              f"{time.time() - t0:.1f} s (first query includes corpus load)", flush=True)
    for tier in TIERS:
        both = [a["rank"] is not None and a["rank"] <= TOP_K or b["rank"] is not None and b["rank"] <= TOP_K
                for a, b in zip(out["variants"]["today"]["rows"], out["variants"][tier]["rows"])]
        out[f"today_or_{tier}"] = {"answered_top_k": sum(both), "rate": round(sum(both) / len(qs), 3)}
        print(f"today OR {tier}: {sum(both)}/{len(qs)} answered in either tier's own top {TOP_K}")
    print()
    print("id   " + "  ".join(f"{v:>12s}" for v in out["variants"]))
    for i, q in enumerate(qs):
        print(f"{q['id']}  " + "  ".join(f"{str(out['variants'][v]['rows'][i]['rank']):>12s}"
                                          for v in out["variants"]))
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
