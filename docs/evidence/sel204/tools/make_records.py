"""SEL-204: register AD-037 ADDENDUM 15's ruling (AD-037-R36) with `seldon decision accept --from`, each
sourced at its bullet in the addendum (AD-033-R2), then amend AD-037-R6, which the addendum amends.

SEL-161's `docs/evidence/sel161/tools/make_records.py`, with the note, the labels and the amendment changed. Run
from the worktree root after the note is final (a record hashes the whole note file):
    python docs/evidence/sel204/tools/make_records.py cc:0c6c975e <task file>
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

NOTE = Path("docs/design/AD-037_ADDENDUM_15_a_parts_reading_counts_every_part_recorded_by_its_token_count_is_taken_for_"
            "every_launch_once_its_session_exits_and_opens_no_huddle_on_a_hand_line.md")
RULING = re.compile(r"^- \*\*(AD-037-R\d+)\. (.+?)\.?\*\*\s*$")
LABELS = [f"AD-037-R{n}" for n in range(36, 37)]
AMEND = {
    "seldon:AD-037-R6": ("(c) what earned value counts, when the reading is taken, and the huddle at CPI below 0.8",
                         "Earned value is the planned share of every Part whose `part_complete` carries a token count "
                         "no higher than the reading's; the reading is taken for every inspected launch once after its "
                         "session exits and before its merge round; a CPI reading opens no huddle, and the 0.8 line "
                         "(`cpi_huddle_below`) is withdrawn (AD-037-R36)."),
}


def rulings(lines: list) -> list:
    out = []
    for i, line in enumerate(lines):
        m = RULING.match(line)
        if not m:
            continue
        end = i + 1
        while end < len(lines) and lines[end].startswith("  ") and lines[end].strip():
            end += 1
        out.append({"label": m.group(1), "statement": m.group(2), "first": i + 1, "last": end,
                    "text": "\n".join(lines[i:end]) + "\n"})
    return out


def run(cmd: list, label: str) -> int:
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(label, "rc", p.returncode, (p.stdout + p.stderr).strip()[-400:])
    return p.returncode


def main(decided_by: str, task_file: str) -> int:
    lines = NOTE.read_text(encoding="utf-8").splitlines()
    found = rulings(lines)
    assert [r["label"] for r in found] == LABELS, [r["label"] for r in found]
    for r in found:
        record = {"id": f"seldon:{r['label']}", "kind": "decision", "statement": r["statement"],
                  "source": {"path": str(NOTE), "lines": [r["first"], r["last"]], "text": r["text"]},
                  "scope": ["seldon"], "rationale": {"path": str(NOTE), "anchor": r["label"]},
                  "consumer": [task_file]}
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as fh:
            yaml.safe_dump(record, fh, sort_keys=False, allow_unicode=True)
        if run([sys.executable, "-m", "seldon", "decision", "accept", "--from", fh.name, "--decided-by", decided_by,
                "--receipt", f"{NOTE}:{r['first']}: {r['label']}", "--receipt", task_file,
                "--reason", f"SEL-204: AD-037 ADDENDUM 15 section 5, {r['label']}"], r["label"]):
            return 1
    for qid, (clause, text) in AMEND.items():
        if run([sys.executable, "-m", "seldon", "decision", "amend", qid, "--clause", clause, "--text", text,
                "--by", "seldon:AD-037-R36", "--decided-by", decided_by, "--receipt", str(NOTE),
                "--reason", "SEL-204: AD-037 ADDENDUM 15 amends it (its header and section 6)"], qid):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
