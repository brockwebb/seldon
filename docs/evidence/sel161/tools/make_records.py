"""SEL-161: register AD-037 ADDENDUM 14's rulings (AD-037-R33 to R35) with `seldon decision accept --from`, each
sourced at its bullet in the addendum (AD-033-R2), then amend AD-037-R26 and R27, which the addendum amends.

SEL-114's `docs/evidence/sel114/tools/make_records.py`, with the note, the labels and the amendments changed. Run
from the worktree root after the note is final (a record hashes the whole note file):
    python docs/evidence/sel161/tools/make_records.py cc:b7498272 <task file>
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

NOTE = Path("docs/design/AD-037_ADDENDUM_14_a_seldon_release_reaches_each_consumer_at_stated_times_after_its_own_gate_"
            "has_passed_on_it.md")
RULING = re.compile(r"^- \*\*(AD-037-R\d+)\. (.+?)\.?\*\*\s*$")
LABELS = [f"AD-037-R{n}" for n in range(33, 36)]
AMEND = {
    "seldon:AD-037-R26": ("which release a console-script process reads",
                          "It reads `SELDON_RELEASE` if named, else the link of the nearest repository at or above its "
                          "working directory that has one (AD-037-R33), else `current`."),
    "seldon:AD-037-R27": ("where the smoke runs",
                          "The smoke runs in seldon and in every dispatching repository that follows `current`; a "
                          "repository pinned under AD-037-R33 is pinned before `current` moves and is tried at its "
                          "own stated times (AD-037-R34)."),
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
                "--reason", f"SEL-161: AD-037 ADDENDUM 14 section 6, {r['label']}"], r["label"]):
            return 1
    for qid, (clause, text) in AMEND.items():
        if run([sys.executable, "-m", "seldon", "decision", "amend", qid, "--clause", clause, "--text", text,
                "--by", "seldon:AD-037-R33", "--decided-by", decided_by, "--receipt", str(NOTE),
                "--reason", "SEL-161: AD-037 ADDENDUM 14 amends it (its header)"], qid):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
