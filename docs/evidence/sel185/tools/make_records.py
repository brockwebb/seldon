"""SEL-185: write the register records of AD-036 ADDENDUM 27's rulings (AD-036-R52 to R57) with `seldon decision
accept --from`, one per ruling, each sourced at its bullet in the addendum (AD-033-R2). The form is SEL-114's
`docs/evidence/sel114/tools/make_records.py`. Run it only once the note is final: a record hashes the note's bytes.

Run from the worktree root (so `python -m seldon` is this branch's code):
    python docs/evidence/sel185/tools/make_records.py cc:7ac6bf92 <task file>
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

NOTE = Path("docs/design/AD-036_ADDENDUM_27_what_a_session_learns_reaches_the_next_at_the_point_of_use_and_a_lesson_"
            "that_stops_being_true_is_retired.md")
PLAN = "cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md"
RULING = re.compile(r"^- \*\*(AD-036-R\d+)\. (.+?)\.?\*\*\s*$")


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
                    "text": "\n".join(lines[i:end])})
    return out


def main(decided_by: str, task_file: str) -> int:
    lines = NOTE.read_text(encoding="utf-8").splitlines()
    found = rulings(lines)
    assert [r["label"] for r in found] == [f"AD-036-R{n}" for n in range(52, 58)], [r["label"] for r in found]
    for r in found:
        record = {"id": f"seldon:{r['label']}", "kind": "decision", "statement": r["statement"],
                  "source": {"path": str(NOTE), "lines": [r["first"], r["last"]], "text": r["text"]},
                  "scope": ["seldon"], "rationale": {"path": str(NOTE), "anchor": r["label"]},
                  "consumer": [PLAN, task_file]}
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as fh:
            yaml.safe_dump(record, fh, sort_keys=False, allow_unicode=True)
        cmd = [sys.executable, "-m", "seldon", "decision", "accept", "--from", fh.name, "--decided-by", decided_by,
               "--receipt", f"{NOTE}:{r['first']}: {r['label']}", "--receipt", task_file,
               "--reason", f"SEL-185: AD-036 ADDENDUM 27 section 4, {r['label']}; demand from 1,177 dispatched "
                           f"sessions (docs/evidence/sel185/demand.md); the operator's words of 2026-12-07 21:40, "
                           f"21:46 and 21:54 EST"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        print(r["label"], "rc", p.returncode, (p.stdout + p.stderr).strip()[-400:])
        if p.returncode != 0:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
