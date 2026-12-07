"""SEL-172: the failing cases of recorder units, with the first lines of each failure, from the units' junit files.

Usage: python failures.py <recorder out dir> <unit> [<unit> ...]
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main(out: Path, units: list) -> int:
    for u in units:
        j = out / "cov" / u.replace("/", "__") / "junit.xml"
        if not j.is_file():
            print(f"{u}: no junit at {j}")
            continue
        for tc in ET.parse(j).getroot().iter("testcase"):
            for c in tc:
                if c.tag in ("failure", "error"):
                    msg = (c.get("message") or "").strip().replace("\n", " ")[:400]
                    print(f"{u}::{tc.get('name')} [{c.tag}] {msg}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2:]))
