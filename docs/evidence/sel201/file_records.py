"""SEL-201: file AD-036 ADDENDUM 29's decision records (three accepted rulings, five amendments), from the note's bytes.

Run ONLY after the note is final and `seldon prior-art verify` passes on it: each record hashes the whole note file
(SEL-183), so any later edit makes them stale. Run from the repository root with the worktree's code on PYTHONPATH:

    python docs/evidence/sel201/file_records.py --decided-by cc:<task id8>

Each new record's source is the ruling's bold line and its `Why:` paragraph, as AD-036-R58's record (00561) carries.
Each amendment is `seldon decision amend` with the clause and text of section 4's numbered item, `--by` the record of
the ruling that makes the rename (AD-036-R59).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

NOTE = Path("docs/design/AD-036_ADDENDUM_29_the_library_arm_is_renamed_the_graph_arm_and_every_library_receipt_keeps_"
            "verifying.md")
TASK = ("cc_tasks/2026-12-09_SEL-201_filing_f8637fd8_is_answered_seldons_prior_art_library_arm_is_renamed_the_graph_"
        "arm.md")
FILING = "cc_tasks/2026-12-05_filing_from_factory_the_operator_wants_one_thing_called_library_factor.md"
REASON = ("SEL-201: AD-036 ADDENDUM 29; factory filing f8637fd8; operator 2026-12-05 13:25 EST \"Library is supposed "
          "to be the ONE thing. Anything else is merged into it or renamed.\"; factory other_libraries.md row 5 adopted")
CONSUMERS = {
    "R59": ["seldon/commands/prior_art.py", "seldon/mcp_server.py", "seldon/core/filing_look.py", TASK],
    "R60": ["seldon/core/prior_art.py", TASK],
    "R61": ["seldon/core/prior_art.py", "cc_tasks/2026-12-09_SEL-202_seldon_yaml_names_the_graph_arms_block_prior_art_"
            "graphs_once_the_release_reads_it.md", TASK],
}
_RULE_RE = re.compile(r"^- \*\*AD-036-(R\d+)\. (.+?)\.\*\*\s*$")
_AMEND_RE = re.compile(r"^- Amendment (29\.\d) to AD-036-(R\d+), its clause (.+?): (.+)$")


def rulings(lines: list) -> list:
    out = []
    for i, line in enumerate(lines):
        m = _RULE_RE.match(line)
        if not m:
            continue
        j = i + 1
        while j < len(lines) and lines[j].startswith("  "):
            j += 1
        out.append({"rule": m.group(1), "statement": m.group(2), "start": i + 1, "end": j,
                    "text": "\n".join(lines[i:j])})
    return out


def amendments(lines: list) -> list:
    """Section 4's items, each joined across its wrapped lines."""
    items, cur = [], None
    for i, line in enumerate(lines):
        if line.startswith("- Amendment 29."):
            cur = {"line": i + 1, "text": line}
            items.append(cur)
        elif cur is not None and line.startswith("  "):
            cur["text"] += " " + line.strip()
        else:
            cur = None
    out = []
    for it in items:
        m = _AMEND_RE.match(it["text"])
        if not m:
            sys.exit(f"amendment at line {it['line']} is not `- Amendment 29.n to AD-036-Rn, its clause ...: ...`")
        out.append({"number": m.group(1), "rule": m.group(2), "clause": m.group(3), "text": m.group(4),
                    "line": it["line"]})
    return out


def run(argv: list) -> None:
    print("$", " ".join(argv))
    done = subprocess.run(argv, text=True, capture_output=True)
    print(done.stdout, done.stderr, sep="")
    if done.returncode != 0:
        sys.exit(f"exit {done.returncode}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--decided-by", required=True)
    ap.add_argument("--date", default="2026-12-09")
    args = ap.parse_args()
    lines = NOTE.read_text().splitlines()
    rs = rulings(lines)
    if [r["rule"] for r in rs] != ["R59", "R60", "R61"]:
        sys.exit(f"expected rulings R59, R60, R61; found {[r['rule'] for r in rs]}")
    for r in rs:
        record = {"id": f"seldon:AD-036-{r['rule']}", "kind": "decision", "statement": r["statement"],
                  "source": {"path": str(NOTE), "lines": [r["start"], r["end"]], "text": r["text"]},
                  "scope": ["seldon"], "rationale": {"path": str(NOTE), "anchor": f"AD-036-{r['rule']}"},
                  "consumer": CONSUMERS[r["rule"]]}
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as fh:
            yaml.safe_dump(record, fh, sort_keys=False, allow_unicode=True)
        run([sys.executable, "-m", "seldon", "decision", "accept", "--from", fh.name, "--decided-by",
             args.decided_by, "--date", args.date, "--reason", REASON,
             "--receipt", f"{NOTE}:{r['start']}: AD-036-{r['rule']}", "--receipt", FILING])
    am = amendments(lines)
    if [a["rule"] for a in am] != ["R1", "R2", "R3", "R19", "R21"]:
        sys.exit(f"expected amendments to R1, R2, R3, R19, R21; found {[a['rule'] for a in am]}")
    for a in am:
        run([sys.executable, "-m", "seldon", "decision", "amend", f"seldon:AD-036-{a['rule']}",
             "--clause", a["clause"].strip('"'),
             "--text", f"{a['text']} (AD-036 ADDENDUM 29, amendment {a['number']}).",
             "--by", "seldon:AD-036-R59", "--decided-by", args.decided_by, "--date", args.date,
             "--reason", REASON, "--receipt", f"{NOTE}:{a['line']}: Amendment {a['number']}", "--receipt", TASK])


if __name__ == "__main__":
    main()
