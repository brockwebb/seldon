"""SEL-180 (Part A of SEL-178R): would RECALL-001's recall, run on the handoff a coordinator thread opened from, have
printed the records behind the two misses of 2026-12-07 ("Observed" item 1)? A preview with today's code and
configuration, no model call (the served arm is off, so no encoder is loaded either), run from factory's checkout
because the coordinator is factory's.

Misses: (1) critical-thinking-ai CTAI-089's RESULT (the whole-suite tabulation); (2) the spend decision: seldon
SEL-158's RESULT or addenda, SEL-170's RESULT, factory DN-022.

Usage (from seldon's repository root):
    python docs/evidence/sel178/tools/h2_preview.py <factory checkout> <handoff path relative to it> [--as-of DATE]
"""
from __future__ import annotations

import argparse
import fnmatch
import sys
from pathlib import Path

import yaml

from seldon.core import recall as R

MISSES = {
    "M1_ctai089": ["critical-thinking-ai:cc_tasks/2026-12-06_CTAI-089_*"],
    "M2_spend": ["seldon:cc_tasks/2026-12-06_SEL-158_*", "seldon:cc_tasks/*SEL-170_*",
                 "factory:docs/design/2026-12-06_DN-022_*"],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("factory")
    ap.add_argument("handoff")
    ap.add_argument("--as-of")
    a = ap.parse_args()
    fdir = Path(a.factory).resolve()
    config = yaml.safe_load((fdir / "seldon.yaml").read_text())
    text = (fdir / a.handoff).read_text()
    r = R.recall(fdir, config, text, task_stem=Path(a.handoff).stem, use_served=False, as_of=a.as_of)
    print(f"handoff: {a.handoff}\nquery terms: {len(r.query.split())}  hits printed: {len(r.hits)}")
    for h in r.hits:
        print("  ", h.line()[:200])
    for name, pats in MISSES.items():
        found = [h for h in r.hits if any(fnmatch.fnmatch(f"{h.repo}:{h.path}", p) for p in pats)]
        print(f"{name}: {'PRINTED' if found else 'not printed'}")
    for n in r.notes:
        print("note:", n[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
