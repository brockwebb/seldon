"""SEL-061 Part A and B.2: the recall audit's hits split by the selection that chose them, and the same-title predecessor.

`seldon qc recall-audit` (SEL-060, `seldon/core/recall_audit.py`) counts every session since recall was turned on and
drops the `why` line each hit carries in its `recall_listed` record. SEL-061 Part A separates the sessions the new
selection (`recall.selection.mode: touch`, AD-031-R5) chose hits for: a hit with a non-empty `why` was chosen by it.
This script re-uses the audit's own per-repository pass (`audit_repository`, so "opened" and "used" are counted by the
SEL-060 rules unchanged) and joins each hit's `why` from the same store the audit reads.

Part B.2 measures, on the same sessions, the hit SEL-060's replay (`docs/evidence/sel060/replay.md` section 2) found
factory's sessions opening unprompted: the RESULT of the previous task with the same title. Two definitions, both
reported:

- `title`: the latest earlier task in the repository with the same code prefix (`OODA`, `FAC`) and the same title once
  digits are removed (`the_coordinators_check_in_found_N_changes...`), whose RESULT reached the checkout's history
  before the session's first launch (`landed_times`, committer time);
- `prefix`: the latest earlier task with the same code prefix and a lower number, same landing rule.

"Opened" for the predecessor is the audit's `opened()` on the session's own tool inputs (Write/Edit excluded).

Zero model calls, zero network; reads logs and git history (about two minutes for every repository), so it carries no
checkpoint (constitution section 15's scope is paid, networked or over-two-minute loops; this is one pass, re-run whole).

Usage (from the seldon checkout): python docs/evidence/sel061/split_by_selection.py --out docs/evidence/sel061/split.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from seldon.config import load_project_config
from seldon.core import recall_audit as RA
from seldon.core.events import read_events

#: Task stems: date, code (prefix-number, optional letter suffix), title.
STEM_RE = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})_(?P<prefix>[A-Za-z][A-Za-z0-9]*)-(?P<num>\d+)(?P<suf>[A-Za-z]?)_"
                     r"(?P<title>.+)$")
NOT_TASK_RE = re.compile(r"(?i)_(RESULT|ADDENDUM)")


def norm_title(title: str) -> str:
    """The title without its digits: `found_2_changes` and `found_8_changes` are one recurring title."""
    return re.sub(r"_+", "_", re.sub(r"\d+", "", title.lower())).strip("_")


def task_index(root: Path) -> list:
    """Every task file of a repository with a RESULT on disk: `{stem, prefix, num, title, result_rel}`."""
    out = []
    d = root / "cc_tasks"
    if not d.is_dir():
        return out
    for p in d.glob("*.md"):
        if NOT_TASK_RE.search(p.stem):
            continue
        m = STEM_RE.match(p.stem)
        if not m:
            continue
        res = d / f"{p.stem}_RESULT.md"
        if not res.is_file():
            continue
        out.append({"stem": p.stem, "date": m.group("date"), "prefix": m.group("prefix").upper(),
                    "num": int(m.group("num")), "title": norm_title(m.group("title")),
                    "result_rel": f"cc_tasks/{res.name}"})
    return out


def predecessor(stem: str, index: list, landed: dict, launch_epoch: float, mode: str):
    """The latest earlier same-prefix task (and, for `title`, same digit-less title) whose RESULT landed before launch."""
    m = STEM_RE.match(stem)
    if not m:
        return None
    prefix, num, title = m.group("prefix").upper(), int(m.group("num")), norm_title(m.group("title"))
    best = None
    for t in index:
        if t["prefix"] != prefix or t["num"] >= num or t["stem"] == stem:
            continue
        if mode == "title" and t["title"] != title:
            continue
        if landed.get(t["result_rel"], 0.0) > launch_epoch or landed.get(t["result_rel"], 0.0) == 0.0:
            continue
        if best is None or t["num"] > best["num"]:
            best = t
    return best


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, help="JSON: every session row with each hit's why, and the predecessor rows")
    args = ap.parse_args(argv)

    project = Path.cwd()
    repos = RA.registered_repositories(project, load_project_config())
    universe = RA.task_file_names(repos.values())
    rows = []
    for name, root in repos.items():
        root = Path(root)
        if not root.is_dir():
            print(f"{name}: {root} does not exist", file=sys.stderr)
            continue
        audit = RA.audit_repository(name, root, universe)
        if not audit["sessions"]:
            print(f"{name}: no sessions ({'; '.join(audit['notes']) or 'none since recall'})", file=sys.stderr)
            continue
        listed = RA._listed_by_stem(read_events(root))
        index = task_index(root)
        landed = RA.landed_times(root, [t["result_rel"] for t in index])
        ld = RA.log_dir_of(root)
        for s in audit["sessions"]:
            payloads = (listed.get(s["stem"]) or {}).get("hits") or {}
            for h in s["hits"]:
                h["why"] = (payloads.get(h["id"]) or {}).get("why") or ""
            selection = "touch" if any(h["why"] for h in s["hits"]) else ("lexical" if s["hits"] else "empty")
            pred_rows = {}
            if (root / "cc_tasks" / f"{s['stem']}.md").is_file():
                launch = RA._epoch(s["launched"])
                log = RA.parse_log(ld / f"{s['stem']}.log")
                handed = {h["id"] for h in s["hits"]}
                for mode in ("title", "prefix"):
                    p = predecessor(s["stem"], index, landed, launch, mode)
                    if p is None:
                        continue
                    hid = f"{name}:{p['stem']}_RESULT"
                    op, _ = RA.opened({"id": hid, "kind": "result"}, log.inputs, universe)
                    pred_rows[mode] = {"id": hid, "handed": hid in handed, "opened": op}
            rows.append({"repo": name, "stem": s["stem"], "launched": s["launched"], "selection": selection,
                         "result": s["result"], "hits": s["hits"], "predecessor": pred_rows})
        print(f"{name}: {len(audit['sessions'])} sessions", file=sys.stderr)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(rows, indent=0) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
