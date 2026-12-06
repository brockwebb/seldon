"""SEL-169 Part A step 3: replay seldon's merged changes of the last N days against the reach table.

Usage: python replay.py <tree> <checkpoint.jsonl> <junit.xml> <out.json> --clone <recorded tree> [--since ...]

Three readings of each merge: A, code by the function each changed line is in (a line outside every function selects
every test that ran the module's import-time block) and non-code by declared slices (unmatched: full); B, A with an
unmatched non-code path selecting the tests that read it; C, B with a module-level line selecting by the names its
statement binds (NameRTS's global-variable nodes), unless the statement is an unnamed side effect at import.

The merges are main's reflog fast-forwards (`merge worktree-<name>: Fast-forward`; the entry before it is the base:
SEL-047's method). For each, the changed paths are planned by `reach_index` (code by recorded reach, every other path
by seldon.yaml's declared slices as of `<tree>`'s HEAD). Seconds come from one whole-suite junit: per test file, the sum
of its test cases' times (test-seconds, serial); a plan's share of the suite's test-seconds is reported beside the
share of test files, and the junit's own wall time is the whole suite's. A reading, not a gate: nothing is run.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reach_index as RI  # noqa: E402


def merges(tree: Path, since: str) -> list[dict]:
    out = RI.git(tree, "reflog", "show", "main", "--date=iso-strict", "--format=%H|%gd|%gs")
    rows = [ln.split("|", 2) for ln in out.splitlines() if ln.count("|") >= 2]
    found = []
    for i, (h, gd, gs) in enumerate(rows):
        if "Fast-forward" not in gs or not gs.startswith("merge "):
            continue
        when = gd[gd.index("{") + 1:gd.rindex("}")]
        if when < since:
            continue
        base = rows[i + 1][0] if i + 1 < len(rows) else None
        if base:
            found.append({"commit": h, "base": base, "when": when, "branch": gs.split()[1].rstrip(":")})
    return list(reversed(found))


def junit_seconds(path: Path) -> tuple[dict, float, int]:
    root = ET.parse(path).getroot()
    per: dict[str, float] = {}
    n = 0
    for tc in root.iter("testcase"):
        cls = tc.get("classname", "")
        f = cls.split(".")
        # classname is `tests.test_x` or `tests.test_x.TestClass`
        mod = next((i for i, part in enumerate(f) if part.startswith("test_")), None)
        if mod is None:
            continue
        name = "/".join(f[:mod + 1]) + ".py"
        per[name] = per.get(name, 0.0) + float(tc.get("time") or 0)
        n += 1
    suites = [s for s in root.iter("testsuite")]
    wall = max((float(s.get("time") or 0) for s in suites), default=0.0)
    return per, wall, n


def plan(tree: Path, table: dict, gcfg_raw: dict, base: str, new: str, test_files: list[str], nidx: dict,
         per: dict) -> dict:
    from seldon.core import gate_plan as GP
    gcfg = GP.load_gate_config(gcfg_raw.get("gate"), gcfg_raw.get("gate_command"))
    changed = [p for p in RI.git(tree, "diff", "--name-only", "--no-renames", base, new).splitlines() if p]
    reasons, selected, wide, unseen, skipped_lines, unmatched = [], set(), [], [], 0, []
    sel_c, side_c, wide_c, names_c = set(), [], [], {}
    code = [p for p in changed if p.endswith(".py")]
    if "seldon.yaml" in changed:
        before, after = RI.show(tree, base, "seldon.yaml"), RI.show(tree, new, "seldon.yaml")
        if GP._gate_conf(before) != GP._gate_conf(after):
            reasons.append("gate_config_changed: seldon.yaml")
    for p in changed:
        if Path(p).name == "conftest.py":
            reasons.append(f"conftest: {p}")
            continue
        if GP._any(p, gcfg["full_paths"]):
            reasons.append(f"full_path: {p}")
            continue
        if GP._any(p, gcfg["test_globs"]):
            if p in test_files:
                selected.add(p)
                sel_c.add(p)
            continue
        if p.endswith(".py"):
            det = RI.changed_detail(tree, base, new, p)
            quals, sk = det["quals"], det["skipped"]
            skipped_lines += sk
            if p not in table["files"]:
                unseen.append(p)
                continue
            got, w = RI.select_for_quals(table, p, quals)
            selected |= got
            wide += w
            # Variant C: a module-level line selects by the names its statement binds, unless it is an unnamed side
            # effect at import (then the module's importers, as in A).
            got_c, _ = RI.select_for_quals(table, p, quals - {"<module>"})
            sel_c |= got_c
            if "<module>" in quals:
                if det["side_effect"]:
                    sel_c |= table["by_func"].get((p, "<module>"), set())
                    side_c.append(p)
                else:
                    got_n, w_n = RI.select_for_names(table, nidx, p, det["names"])
                    sel_c |= got_n
                    wide_c += w_n
                    names_c[p] = sorted(det["names"])
                    # The import smoke: one test file that runs the module's import-time block, the cheapest.
                    importers = table["by_func"].get((p, "<module>"), set())
                    if importers:
                        sel_c.add(min(importers, key=lambda f: (per.get(f, float("inf")), f)))
            continue
        hit = False
        for s in gcfg["slices"]:
            if GP._any(p, s["paths"]):
                hit = True
                for t in s["tests"]:
                    got_s = {f for f in test_files if GP.glob_match(f, t)}
                    selected |= got_s
                    sel_c |= got_s
        if not hit:
            reasons.append(f"unmatched: {p}")
            unmatched.append(p)
    selected &= set(test_files)
    # Variant B (measured reads): a path no slice names selects the test files whose process trees read it, or listed
    # a directory above it, instead of making the plan full. The other full reasons stand.
    readers = set()
    for p in unmatched:
        readers |= RI.readers(table, p)
    reasons_b = [r for r in reasons if not r.startswith("unmatched: ")]
    return {"changed": len(changed), "code": len(code), "reasons": reasons, "full": bool(reasons),
            "selected": sorted(selected), "wide": sorted(set(wide)), "unseen": unseen,
            "skipped_trivial_lines": skipped_lines, "unmatched": unmatched,
            "b_full": bool(reasons_b), "b_reasons": reasons_b,
            "b_selected": sorted((selected | readers) & set(test_files)),
            "b_unread": [p for p in unmatched if not RI.readers(table, p)],
            "c_full": bool(reasons_b), "c_selected": sorted((sel_c | readers) & set(test_files)),
            "c_side_effect": side_c, "c_wide": sorted(set(wide_c)), "c_names": names_c}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tree", type=Path)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("junit", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--since", default="2026-11-29T13:00")
    ap.add_argument("--clone", type=Path, required=True, help="the tree the table was recorded on (its source)")
    a = ap.parse_args()
    table = RI.load_table(a.ckpt)
    per, wall, ntests = junit_seconds(a.junit)
    total_secs = sum(per.values())
    test_files = sorted(table["units"])
    head_cfg = yaml.safe_load((a.tree / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    nidx = RI.name_index(table, a.clone)
    rows = []
    for m in merges(a.tree, a.since):
        p = plan(a.tree, table, head_cfg, m["base"], m["commit"], test_files, nidx, per)
        files = test_files if p["full"] else p["selected"]
        secs = sum(per.get(f, 0.0) for f in files)
        files_b = test_files if p["b_full"] else p["b_selected"]
        p["b_files_selected"] = len(files_b)
        p["b_test_seconds"] = round(sum(per.get(f, 0.0) for f in files_b), 1)
        p["b_share_seconds"] = round(p["b_test_seconds"] / total_secs, 4) if total_secs else None
        files_c = test_files if p["c_full"] else p["c_selected"]
        p["c_files_selected"] = len(files_c)
        p["c_test_seconds"] = round(sum(per.get(f, 0.0) for f in files_c), 1)
        p["c_share_seconds"] = round(p["c_test_seconds"] / total_secs, 4) if total_secs else None
        subj = RI.git(a.tree, "log", "-1", "--format=%s", m["commit"]).strip()
        rows.append({**m, **p, "subject": subj[:120], "files_selected": len(files), "files_total": len(test_files),
                     "test_seconds": round(secs, 1), "share_seconds": round(secs / total_secs, 4) if total_secs else None})
    json.dump({"since": a.since, "junit": str(a.junit), "junit_wall_s": wall, "junit_tests": ntests,
               "suite_test_seconds": round(total_secs, 1), "files_total": len(test_files), "merges": rows},
              a.out.open("w"), indent=1)
    code_rows = [r for r in rows if r["code"]]
    print(f"{len(rows)} merges since {a.since}; {len(code_rows)} change code; written {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
