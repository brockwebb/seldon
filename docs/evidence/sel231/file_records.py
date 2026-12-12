"""SEL-231: file AD-036 ADDENDUM 30's decision records (two accepted rulings, one amendment), from the note's bytes.

Run ONLY after the note is final and `seldon prior-art verify` passes on it: each record hashes the whole note file
(SEL-183), so any later edit makes them stale. Run from the repository root with the worktree's code on PYTHONPATH:

    python docs/evidence/sel231/file_records.py --decided-by cc:<task id8>

Each new record's source is the ruling's bold line and its `Why:` paragraph, as AD-036-R58's record (00561) carries.
Each amendment is `seldon decision amend` with the clause and text of section 4's numbered item, `--by` the record of
the ruling that adds the saved-receipt line (AD-036-R62).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

NOTE = Path("docs/design/AD-036_ADDENDUM_30_a_receipt_is_saved_and_cited_by_reference_and_rows_read_and_found_off_"
            "topic_have_their_own_form.md")
TASK = ("cc_tasks/2026-12-12_SEL-231_a_prior_art_search_saves_its_receipts_and_rows_read_and_found_off_topic_have_"
        "their_own_form.md")
FILING = ("cc_tasks/2026-12-09_filing_from_factory_prior_art_receipts_are_printed_not_saved_and_a_search_with_only_word_"
          "overlap_cannot_be_recorded_as_read.md")
REASON = ("SEL-231: AD-036 ADDENDUM 30; factory filing 2e6adc3a (receipts printed not saved; no form for rows read and "
          "none on topic); PRISMA-S / PRISMA 2020 screening record and content-addressed reference adopted")
CONSUMERS = {
    "R62": ["seldon/core/prior_art.py", "seldon/commands/prior_art.py", "seldon/mcp_server.py", "seldon/core/hooks.py",
            TASK],
    "R63": ["seldon/core/prior_art.py", "seldon/commands/prior_art.py", TASK],
}
_RULE_RE = re.compile(r"^- \*\*AD-036-(R\d+)\. (.+?)\.\*\*\s*$")
_AMEND_RE = re.compile(r"^- Amendment (30\.\d) to AD-036-(R\d+), its clause (.+?): (.+)$")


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
        if line.startswith("- Amendment 30."):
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
            sys.exit(f"amendment at line {it['line']} is not `- Amendment 30.n to AD-036-Rn, its clause ...: ...`")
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
    ap.add_argument("--date", default="2026-12-12")
    args = ap.parse_args()
    lines = NOTE.read_text().splitlines()
    rs = rulings(lines)
    if [r["rule"] for r in rs] != ["R62", "R63"]:
        sys.exit(f"expected rulings R62, R63; found {[r['rule'] for r in rs]}")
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
    if [a["rule"] for a in am] != ["R1"]:
        sys.exit(f"expected one amendment, to R1; found {[a['rule'] for a in am]}")
    for a in am:
        run([sys.executable, "-m", "seldon", "decision", "amend", f"seldon:AD-036-{a['rule']}",
             "--clause", a["clause"].strip('"'),
             "--text", f"{a['text']} (AD-036 ADDENDUM 30, amendment {a['number']}).",
             "--by", "seldon:AD-036-R62", "--decided-by", args.decided_by, "--date", args.date,
             "--reason", REASON, "--receipt", f"{NOTE}:{a['line']}: Amendment {a['number']}", "--receipt", TASK])


if __name__ == "__main__":
    main()
