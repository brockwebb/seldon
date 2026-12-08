"""SEL-188R: parse the first pass's class_chunk_N.md tables into rows keyed by (file, test function).

A first-pass row is one test function (a parametrized one is one row, `[xN]`). Its class cell is read as:
  primary = the first class named (R1, R2, W, W-adapter, unknown); also = the other classes after " + ".
"W (whole command)" is primary W with the qualifier kept.

Usage (library): rows = parse(chunk_dir) -> {(file, function): {...}}
"""
import glob
import os
import re

CLASS_RE = re.compile(r"\b(W-adapter|R1|R2|W|unknown)\b")
# The chunks differ: some put the function name in backticks, some do not. The name is the first test_* token.
ROW_RE = re.compile(r"^\|\s*([0-9]+[a-z]?|[0-9]+-[0-9]+)\s*\|\s*`?([\w:]*test_\w+(?:\[[^\]]*\])?)`?([^|]*)"
                    r"\|([^|]*)\|([^|]*)\|([^|]*)\|(.*)\|\s*$")


def classes_of(cell):
    found = CLASS_RE.findall(cell)
    return found


def parse(chunk_dir):
    rows = {}
    for path in sorted(glob.glob(os.path.join(chunk_dir, "class_chunk_*.md"))):
        chunk = re.search(r"class_chunk_(\d+)", path).group(1)
        current = None
        for lineno, line in enumerate(open(path), 1):
            m = re.match(r"^##\s+(tests/)?(test_[\w]+\.py)", line)
            if m:
                current = m.group(2)
                continue
            m = ROW_RE.match(line)
            if not m or current is None:
                continue
            num, func, mult, cls, rule, stage, evid = m.groups()
            func = func.split("::")[-1].split("[")[0]
            cl = classes_of(cls)
            rows[(current, func)] = {
                "chunk": f"chunk_{chunk}", "line": lineno, "file": current, "function": func,
                "mult": mult.strip(), "class_cell": cls.strip(), "class": cl[0] if cl else "unparsed",
                "also": cl[1:], "rule": rule.strip(), "stage": stage.strip(), "evidence": evid.strip(),
            }
    return rows


def function_of(test_id):
    """tests/test_x.py::[Class::]test_y[param] -> (test_x.py, test_y)"""
    # A parameter id may itself hold "::" (test_sel076_part_a's commands), so drop the brackets first.
    parts = test_id.split("[", 1)[0].split("::")
    return os.path.basename(parts[0]), parts[-1]
