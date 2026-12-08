"""SEL-188R: read SEL-183's own classification of its five files (classification_launch.md, classification_next4.md)
into rows keyed by (file, test name as written). Columns are found by the header row of each table.

Usage (library): rows(sel183_dir) -> list of dicts {file, test, class, also, rule, stage}
"""
import os
import re

CLS = re.compile(r"\b(W-adapter|R1|R2|W|unknown)\b")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def rows(sel183_dir):
    out = []
    for name, default_file in (("classification_launch.md", "test_dispatch_launch.py"),
                               ("classification_next4.md", None)):
        current, header = default_file, None
        for line in open(os.path.join(sel183_dir, name)):
            m = re.match(r"^##\s+\d+\.\s+tests/(test_\w+\.py)", line)
            if m:
                current, header = m.group(1), None
                continue
            if not line.startswith("|"):
                continue
            cells = _cells(line)
            if "class" in cells:
                header = cells
                continue
            if header is None or set(line.strip()) <= set("|-: "):
                continue
            if len(cells) != len(header):
                continue
            rec = dict(zip(header, cells))
            test = rec.get("test", "").strip("`")
            if not test.startswith("test_"):
                continue
            found = CLS.findall(rec["class"])
            also = found[1:]
            # SEL-183 classed by the claim the name states and put secondary claims in the note. SEL-188R's two-claim
            # rule counts them: a note naming a secondary wiring claim adds W.
            note = rec.get("note", "")
            if re.search(r"\(W\)|half is W|half stays whole-pass|Secondary[^.]*\bW\b", note) and "W" not in also:
                also.append("W")
            if re.search(r"Secondary R2", note) and "R2" not in also:
                also.append("R2")
            out.append({"file": current, "test": test, "class": found[0] if found else "unknown",
                        "also": also, "note": note, "rule": rec.get("where the rule lives", ""),
                        "stage": rec.get("stage", ""), "num": rec.get("#", "")})
    return out
