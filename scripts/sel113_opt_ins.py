"""SEL-113 Part B: every registered repository's parallel opt-in, read now (filing a16f4a24, item 4).

Zero tokens, no network, nothing written to any repository read. For each repository in seldon's registry (factory's
`portfolio.repositories`, which seldon reads as `recall.audit.repositories_from`; one list, never a second copy), it
reads the repository's own `seldon.yaml` directly (ADDENDUM 01 amendment 3, not `seldon dispatch status`): its
`dispatch.max_parallel`, the R9 readings its opt-in is read from (`qc.parallel_records`: its register and imports, and
seldon's), whether each counts (`qc.parallel_readings`), and every finding (`qc.parallel_findings`).

A repository with no `dispatch:` block has no dispatcher: it is a row saying so, not an error (ADDENDUM 01 amendment
3). A repository that cannot be read is a row with its reason, never dropped (as `seldon.core.portfolio` does, R33).

Usage (from a seldon checkout): `python scripts/sel113_opt_ins.py [--out docs/evidence/sel113/opt_ins.md]`.
Exit 0 whatever the readings say; the findings are the evidence, and the RESULT names each repository with one.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "docs" / "evidence" / "sel113" / "opt_ins.md"


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def read_repository(name: str, root: Path) -> dict:
    """One registered repository's opt-in, read from its own `seldon.yaml` and the records R9 reads for it."""
    from seldon.core import qc
    sy = root / "seldon.yaml"
    if not sy.is_file():
        return {"name": name, "root": str(root), "error": f"no seldon.yaml at {sy}"}
    try:
        cfg = yaml.safe_load(sy.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        return {"name": name, "root": str(root), "error": f"{type(exc).__name__}: {exc}"}
    if not isinstance(cfg.get("dispatch"), dict):
        return {"name": name, "root": str(root), "no_dispatch": True}
    try:
        readings = qc.parallel_readings(qc.parallel_records(root, cfg))
    except Exception as exc:  # noqa: BLE001 - a repository whose register does not read is a row with its reason (R33)
        return {"name": name, "root": str(root), "max_parallel": qc.configured_max_parallel(cfg),
                "error": f"its register does not read: {type(exc).__name__}: {exc}"}
    repo = root.resolve().name
    return {"name": name, "root": str(root), "dir_name": repo,
            "max_parallel": cfg["dispatch"].get("max_parallel", qc.MAX_PARALLEL_DEFAULT),
            "readings": [{"id": r["id"], "date": r["date"], "counts": r["problem"] is None, "problem": r["problem"]}
                         for r in readings.get(repo, [])],
            "findings": qc.parallel_findings(sy, readings, config=cfg)}


def render(rows: list, registry_ref: str, now: str) -> str:
    out = ["# SEL-113 Part B: every registered repository's parallel opt-in", "",
           f"Read {now} by `scripts/sel113_opt_ins.py` (zero tokens, read-only) over the registry "
           f"`{registry_ref}`: each repository's own `seldon.yaml` `dispatch.max_parallel`, and the R9 readings its "
           "opt-in is read from (`qc.parallel_records`: its register and seldon's), judged by `qc.parallel_readings` "
           "and `qc.parallel_findings` (AD-037-R9 as amended, ADDENDUM 10; SEL-083, SEL-086). A record that does not "
           "count allows one lane only; since SEL-113 a pass so held runs at one lane rather than refusing.", "",
           "| repository | max_parallel | R9 record | counts | finding |", "|---|---|---|---|---|"]
    for r in rows:
        if r.get("no_dispatch"):
            out.append(f"| {r['name']} | - | - | - | no `dispatch:` block: no dispatcher |")
            continue
        if r.get("error"):
            out.append(f"| {r['name']} | {r.get('max_parallel', '-')} | - | - | unreadable: {_cell(r['error'])} |")
            continue
        recs = r["readings"] or [None]
        findings = list(r["findings"])
        for rec in recs:
            if rec is None:
                rid, counts = "none", "-"
                mine = findings
            else:
                rid, counts = f"{rec['id']} ({rec['date'] or 'undated'})", ("yes" if rec["counts"] else
                                                                           f"no: {rec['problem']}")
                mine = [f for f in findings if rec["id"] in f]
            out.append(f"| {r['name']} | {r['max_parallel']} | {_cell(rid)} | {counts} | "
                       f"{_cell('; '.join(mine)) if mine else 'none'} |")
        rest = [f for f in findings if not any(rec and rec["id"] in f for rec in r["readings"])]
        if r["readings"] and rest:
            out.append(f"| {r['name']} | {r['max_parallel']} | (the repository) | - | {_cell('; '.join(rest))} |")
    held = [r["name"] for r in rows if r.get("findings")]
    out += ["", f"Repositories with a finding: {', '.join(held) if held else 'none'}.", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    from seldon.core import recall_audit as RA
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    config = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8")) or {}
    ref = ((config.get("recall") or {}).get("audit") or {}).get("repositories_from")
    repos = RA.registered_repositories(ROOT, config)
    rows = [read_repository(name, Path(root)) for name, root in repos.items()]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(rows, ref, now), encoding="utf-8")
    print(f"wrote {args.out} ({len(rows)} repositories)")
    for r in rows:
        for f in r.get("findings") or []:
            print(f"  {r['name']}: {f}")
        if r.get("error"):
            print(f"  {r['name']}: unreadable: {r['error']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
