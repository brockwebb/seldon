"""Render the unverified-notes list of docs/evidence/sel084/unverified_notes.md from docs/evidence/sel084/census.json."""
import json
import sys

r = json.load(open("docs/evidence/sel084/census.json"))
out = []
total = sum(v["count"] for v in r["unverified"].values())
addenda = sum(sum(1 for x in v["rows"] if x["exempt_at_commit"]) for v in r["unverified"].values())
out.append(f"Total: {total} files on main ({addenda} addenda or errata, {total - addenda} base notes) with no "
           f"passing verdict for their current bytes, outside each repository's baseline.\n")
out.append("| repository | unverified | of which addenda | of which ever had a verdict (other bytes) | baseline size |")
out.append("|---|---|---|---|---|")
for name, v in r["unverified"].items():
    out.append(f"| {name} | {v['count']} | {sum(1 for x in v['rows'] if x['exempt_at_commit'])} | "
               f"{sum(1 for x in v['rows'] if x['ever_verdict'])} | {v['baseline']} |")
out.append("")
for name, v in r["unverified"].items():
    if not v["rows"]:
        continue
    out.append(f"### {name}\n")
    for x in v["rows"]:
        kind = "addendum" if x["exempt_at_commit"] else "BASE NOTE"
        ever = "; had a verdict for other bytes" if x["ever_verdict"] else ""
        why = "recorded FAIL" if "verdict is fail" in x["why"] else "no verdict for these bytes"
        out.append(f"- `{x['note']}` ({kind}; {why}{ever})")
    out.append("")
sys.stdout.write("\n".join(out))
