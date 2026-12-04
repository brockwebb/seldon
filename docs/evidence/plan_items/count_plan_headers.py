"""SEL-133 Part B evidence: task files carrying a `**Plan:**` header, across every registered repository's `cc_tasks/`.

    python docs/evidence/plan_items/count_plan_headers.py [--project-dir PATH]

Reads the portfolio's registered repositories (`recall.audit.repositories_from` in seldon.yaml, the list factory keeps)
and each one's tracked `cc_tasks/*.md` (`git ls-files`, so an untracked draft is not counted). A file's header block is
read by the same function registration uses (`seldon.core.filing.plan_item_of`). An item is keyed by its full
reference with the plan's home repository spelled out, so `factory:<path>#W3` filed in seldon and `<path>#W3` filed in
factory are one item. Addenda and RESULTs are counted apart: they are never a filing of an item (SEL-133 Part A).
Prints Markdown. Reads only; writes nothing.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import yaml

from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core.recall_audit import registered_repositories


def tracked_task_files(root: Path) -> list[str]:
    r = subprocess.run(["git", "ls-files", "cc_tasks/*.md"], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git ls-files failed in {root}: {r.stderr.strip()}")
    return [ln for ln in r.stdout.splitlines() if ln.count("/") == 1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-dir", default=".")
    args = ap.parse_args(argv)
    project_dir = Path(args.project_dir).resolve()
    config = yaml.safe_load((project_dir / "seldon.yaml").read_text(encoding="utf-8"))
    repos = registered_repositories(project_dir, config)
    per_repo = []
    items: dict = defaultdict(list)
    unparsable, companions = [], []
    for name, root in sorted(repos.items()):
        if not (root / ".git").exists():
            per_repo.append((name, None, None))
            continue
        files = tracked_task_files(root)
        carriers = 0
        for rel in files:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
            if F.PLAN_HEADER_LABEL not in text[:F.PLAN_HEADER_CHARS_DEFAULT].split("\n## ", 1)[0]:
                continue
            base = Path(rel).name
            is_companion = D.is_addendum_name(base) or F._RESULT_NAME_RE.search(base)
            try:
                ref = F.plan_item_of(text, None, home=name)
            except F.FilingError as exc:
                (companions if is_companion else unparsable).append(f"{name}:{rel}: {exc}")
                continue
            if ref is None:
                continue
            if is_companion:
                companions.append(f"{name}:{rel}: {ref}")
                continue
            carriers += 1
            items[(ref.project or name, ref.path, ref.item)].append(f"{name}:{rel}")
        per_repo.append((name, len(files), carriers))

    print("| Repository | Tracked task-directory files | Task files with a `**Plan:**` header |")
    print("|---|---|---|")
    for name, n, c in per_repo:
        print(f"| {name} | {'not a checkout' if n is None else n} | {'' if c is None else c} |")
    total = sum(c for _, _, c in per_repo if c)
    print(f"\nTask files carrying a parsable `**Plan:**` header: **{total}**, naming **{len(items)}** distinct items.\n")
    dups = {k: v for k, v in items.items() if len(v) > 1}
    print(f"Items named by two or more task files: **{len(dups)}**.\n")
    for (home, path, item), files in sorted(dups.items()):
        print(f"- `{home}:{path}#{item}`:")
        for f in files:
            print(f"  - `{f}`")
    print(f"\nTask files whose `**Plan:**` line does not parse: **{len(unparsable)}**.\n")
    for u in unparsable:
        print(f"- {u}")
    print(f"\nAddenda or RESULTs with a `**Plan:**` line (never a filing): **{len(companions)}**.\n")
    for c in companions:
        print(f"- {c}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
