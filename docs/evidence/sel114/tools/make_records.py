"""SEL-114: write the register records of AD-037 ADDENDUM 11's rulings (AD-037-R26 to R30) with `seldon decision
accept --from`, one per ruling, each sourced at its bullet in the addendum (AD-033-R2).

Run from the worktree root (so `python -m seldon` is this branch's code):
    python docs/evidence/sel114/tools/make_records.py <decided-by> <task file>
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

NOTE = Path("docs/design/AD-037_ADDENDUM_11_a_dispatcher_process_runs_one_pinned_release_from_start_to_finish.md")
RULING = re.compile(r"^- \*\*(AD-037-R\d+)\. (.+?)\.?\*\*\s*$")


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
    assert [r["label"] for r in found] == [f"AD-037-R{n}" for n in range(26, 31)], [r["label"] for r in found]
    for r in found:
        record = {"id": f"seldon:{r['label']}", "kind": "decision", "statement": r["statement"],
                  "source": {"path": str(NOTE), "lines": [r["first"], r["last"]], "text": r["text"]},
                  "scope": ["seldon"], "rationale": {"path": str(NOTE), "anchor": r["label"]},
                  "consumer": [task_file]}
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as fh:
            yaml.safe_dump(record, fh, sort_keys=False, allow_unicode=True)
        cmd = [sys.executable, "-m", "seldon", "decision", "accept", "--from", fh.name, "--decided-by", decided_by,
               "--receipt", f"{NOTE}:{r['first']}: {r['label']}", "--receipt", task_file,
               "--reason", f"SEL-114: AD-037 ADDENDUM 11 section 4, {r['label']} (factory filing 1d8927b5)"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        print(r["label"], "rc", p.returncode, (p.stdout + p.stderr).strip()[-400:])
        if p.returncode != 0:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
