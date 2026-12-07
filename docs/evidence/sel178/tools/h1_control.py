"""SEL-180 (Part A of SEL-178R): H1's control set, the questions that pass today, and whether a widened include
pushes them out of the top 5.

The control questions are not written by this task. They are the internal receipts authors already ran and cited in
design notes: each receipt line `internal receipt: query "Q" | repo R@sha | hits P:L, ...` gives a query Q and the
file P (in repository R) its author cited as the answer. Selection rule, fixed before any rank was read:
  1. design notes (`docs/design/*.md`, addenda included) in seldon and factory, newest file name first;
  2. every internal receipt in them with at least one cited hit; the answer set is that receipt's cited hit paths;
  3. one receipt per distinct query text, newest first;
  4. keep a receipt when its answer ranks in the top 5 today (it "passes today"), until 20 are kept.
Then each kept receipt is ranked again with the widened includes of `h1_rank.py`.

Usage (from the repository root):
    python docs/evidence/sel178/tools/h1_control.py [--out FILE.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h1_rank import TOP_K, WIDENINGS, variant_settings  # noqa: E402

from seldon.core import prior_art as PA  # noqa: E402

RECEIPT = re.compile(r'internal receipt: query "([^"]+)" \| repo ([^@\s]+)@\S+ \| hits (.+)$')
WANT = 20
REPOS = {"seldon": None, "factory": "../factory"}  # paths relative to the primary checkout of seldon


def receipts(primary: Path) -> list[dict]:
    notes = []
    for repo, rel in REPOS.items():
        root = primary if rel is None else (primary / rel).resolve()
        for p in (root / "docs" / "design").glob("*.md"):
            notes.append((p.name, repo, p))
    notes.sort(key=lambda t: t[0], reverse=True)
    seen, out = set(), []
    for name, repo, p in notes:
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = RECEIPT.search(line)
            if not m or m.group(3).strip() == "none":
                continue
            q, hit_repo = m.group(1), m.group(2)
            if q in seen:
                continue
            paths = [h.strip().split("#")[0].rsplit(":", 1)[0] for h in m.group(3).split(",") if h.strip()]
            seen.add(q)
            out.append({"note": f"{repo}:docs/design/{name}", "query": q,
                        "answers": [f"{hit_repo}:{x}" for x in paths]})
    return out


def rank(hits, answers):
    pats = [a.split(":", 1) for a in answers]
    for i, h in enumerate(hits, 1):
        if any(h.root == r and h.path == g for r, g in pats):
            return i
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    project_dir = Path.cwd()
    primary = PA.corpus_anchor(project_dir)
    config = yaml.safe_load((project_dir / "seldon.yaml").read_text())
    today = PA.Internal(variant_settings(project_dir, config, None))
    kept, looked = [], 0
    for r in receipts(primary):
        if len(kept) >= WANT:
            break
        looked += 1
        rk = rank(today.search(r["query"])["hits"], r["answers"])
        if rk is not None and rk <= TOP_K:
            kept.append({**r, "today": rk})
    print(f"looked at {looked} receipts, kept {len(kept)} that pass today", flush=True)
    for name, extra in WIDENINGS.items():
        arm = PA.Internal(variant_settings(project_dir, config, extra))
        t0 = time.time()
        for k in kept:
            k[name] = rank(arm.search(k["query"])["hits"], k["answers"])
        still = sum(1 for k in kept if k[name] is not None and k[name] <= TOP_K)
        print(f"{name:12s} still in top {TOP_K}: {still}/{len(kept)}  {time.time() - t0:.1f} s", flush=True)
    for k in kept:
        print(f"  today {k['today']}  " + "  ".join(f"{n} {k[n]}" for n in WIDENINGS) + f"  | {k['query']}")
    if a.out:
        Path(a.out).write_text(json.dumps({"top_k": TOP_K, "looked": looked, "kept": kept}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
