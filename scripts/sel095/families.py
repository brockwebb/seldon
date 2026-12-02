"""SEL-095 Part A step 3, input: the families of SEL-089's structural FAILs, as a census `verify_all.py` reads.

Usage:
    python scripts/sel095/families.py <directory holding the primary checkouts> \
        [--checkpoint docs/evidence/sel089/verify_checkpoint.jsonl] [--out docs/evidence/sel095/families.json]

A structural FAIL is a SEL-089 verdict (newest per unit key) whose every problem is a `missing:` problem: no
`## Prior art` section, or no `### External` / `### Internal` subsection (SEL-089 RESULT, "What the failures are").
Each such note is resolved to its family root (`prior_art.family_root`, SEL-095, AD-036-R40) in its repository's
checkout, and each root is listed once. The output carries:
- `unverified`: `{repo: {"rows": [{"note": <family root>}]}}`, the census shape `scripts/sel089/verify_all.py` reads;
- `members`: one row per SEL-089 note: repo, note, its old FAIL event and problems, and its family root.

Reads files only; no model call, no network, no write outside `--out`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from seldon.core import prior_art as pa  # noqa: E402  (the branch's code, by path)


def structural(rows: list[dict]) -> list[dict]:
    newest: dict = {}
    for r in rows:
        if r.get("status") == "verdict":
            newest[r["key"]] = r
    return [r for r in newest.values() if r["verdict"] == "fail" and r.get("problems")
            and all(p.startswith("missing:") for p in r["problems"])]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("checkouts", type=Path)
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "docs/evidence/sel089/verify_checkpoint.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "docs/evidence/sel095/families.json")
    a = ap.parse_args(argv)
    checkouts = a.checkouts.resolve()
    rows = [json.loads(ln) for ln in a.checkpoint.read_text(encoding="utf-8").splitlines() if ln.strip()]
    members, roots = [], {}
    for r in sorted(structural(rows), key=lambda x: (x["repo"], x["note"])):
        repo_dir = checkouts / r["repo"]
        note = repo_dir / r["note"]
        if not note.is_file():
            print(f"families: refused: {r['repo']}: {r['note']} is not at {note}", file=sys.stderr)
            return 2
        root = pa.family_root(note).relative_to(repo_dir).as_posix()
        members.append({"repo": r["repo"], "note": r["note"], "old_event": r.get("event_id"),
                        "old_sha256": r["sha256"], "old_problems": r["problems"], "family": root,
                        "resolved": root != r["note"]})
        roots.setdefault(r["repo"], [])
        if root not in roots[r["repo"]]:
            roots[r["repo"]].append(root)
    out = {"source": str(a.checkpoint.relative_to(ROOT)) if a.checkpoint.is_relative_to(ROOT) else str(a.checkpoint),
           "no_gate": [], "members": members,
           "unverified": {repo: {"rows": [{"note": n} for n in notes]} for repo, notes in roots.items()}}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"families: {len(members)} structural FAILs, {sum(len(v) for v in roots.values())} families, "
          f"{sum(1 for m in members if not m['resolved'])} judged as themselves -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
