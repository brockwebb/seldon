"""SEL-095 Part A step 3, output: `docs/evidence/sel095/family_reverify.md` from `families.json` and the re-verify
checkpoint (`scripts/sel089/verify_all.py --config scripts/sel095/reverify.yaml`).

Usage:
    python scripts/sel095/render_reverify.py [--families docs/evidence/sel095/families.json]
        [--checkpoint docs/evidence/sel095/reverify_checkpoint.jsonl] [--out docs/evidence/sel095/family_reverify.md]

Per SEL-089 note: its old FAIL event, its family root, the family's new verdict and ledger event, and the problems of
any family still failing, exactly as verify printed them. Reads files only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--families", type=Path, default=ROOT / "docs/evidence/sel095/families.json")
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "docs/evidence/sel095/reverify_checkpoint.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "docs/evidence/sel095/family_reverify.md")
    a = ap.parse_args(argv)
    fam = json.loads(a.families.read_text(encoding="utf-8"))
    verdict: dict = {}
    for ln in a.checkpoint.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if r.get("status") == "verdict":
                verdict[(r["repo"], r["note"])] = r            # newest wins
    members = fam["members"]
    missing = [m for m in members if (m["repo"], m["family"]) not in verdict]
    if missing:
        raise SystemExit(f"render_reverify: no verdict in the checkpoint for {len(missing)} member(s), e.g. "
                         f"{missing[0]['repo']}: {missing[0]['family']}; finish the run first")
    cleared = [m for m in members if verdict[(m["repo"], m["family"])]["verdict"] == "pass"]
    families = sorted({(m["repo"], m["family"]) for m in members})
    fam_pass = [k for k in families if verdict[k]["verdict"] == "pass"]
    repos = sorted({m["repo"] for m in members})
    lines = [
        "# SEL-095: the families of SEL-089's structural FAILs, re-verified as families (AD-036-R7, R40)",
        "",
        "**Input:** `docs/evidence/sel095/families.json` (`scripts/sel095/families.py ../../../..`): every SEL-089 "
        "verdict (newest per unit) whose every problem is a `missing:` problem, resolved to its family root by "
        "`prior_art.family_root`. **Run:** `scripts/sel089/verify_all.py ../../../.. --census "
        "docs/evidence/sel095/families.json --config scripts/sel095/reverify.yaml`, one recorded "
        "`seldon prior-art verify` per family root in its own repository, with this branch's code; each row of "
        "`reverify_checkpoint.jsonl` carries the ledger event id and the commit. **No verdict was waived; no note's "
        "text was edited; 0 model calls.**",
        "",
        f"**Count.** SEL-089's RESULT says 42 structural FAILs; its own checkpoint by its own definition (no "
        f"`## Prior art` section, or no `### External` / `### Internal` subsection) holds **{len(members)}**: squiddy "
        f"has {sum(1 for m in members if m['repo'] == 'squiddy')}, not 2 (DN-034, DN-041 and DN-035's two addenda "
        f"miss only the subsections). All {len(members)} are re-verified here.",
        "",
        f"**Outcome:** {len(families)} families; {len(fam_pass)} PASS, {len(families) - len(fam_pass)} FAIL. "
        f"**{len(cleared)} of the {len(members)} notes are cleared** (their family passes for its current bytes); "
        f"{len(members) - len(cleared)} are not.",
        "",
        "| repository | notes | cleared | families | family pass |",
        "|---|---|---|---|---|",
    ]
    for repo in repos:
        ms = [m for m in members if m["repo"] == repo]
        fs = [k for k in families if k[0] == repo]
        lines.append(f"| {repo} | {len(ms)} | {sum(1 for m in ms if m in cleared)} | {len(fs)} | "
                     f"{sum(1 for k in fs if k in fam_pass)} |")
    for repo in repos:
        lines += ["", f"## {repo}", ""]
        for key in [k for k in families if k[0] == repo]:
            v = verdict[key]
            lines.append(f"### `{key[1]}`: family {v['verdict'].upper()} (event `{v.get('event_id')}`, sha256 "
                         f"`{v['sha256'][:12]}`, {len(v.get('addenda') or [])} addenda and errata read)")
            lines.append("")
            for m in [m for m in members if (m["repo"], m["family"]) == key]:
                old = "; ".join(m["old_problems"])
                how = "" if m["resolved"] else " (no single base under the design directory: judged as itself)"
                lines.append(f"- `{m['note']}`{how}: old FAIL event `{m['old_event']}` ({old}) -> "
                             f"{'**cleared**' if v['verdict'] == 'pass' else 'still FAIL'}")
            if v["verdict"] != "pass":
                lines.append("- family problems:")
                lines += [f"  - {p}" for p in v.get("problems") or []]
            c = v.get("commit") or {}
            if not c.get("committed"):
                lines.append(f"- ledger line not committed by the verify: `{c.get('reason')}` (the standing "
                             f"dispatcher's reconcile commits it, AD-038-R1)")
            lines.append("")
    a.out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"render_reverify: {len(cleared)}/{len(members)} cleared, {len(fam_pass)}/{len(families)} families pass "
          f"-> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
