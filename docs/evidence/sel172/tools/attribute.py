"""SEL-172: does each failing file of a seeded run name its seed? A failure whose text names `SEL169_SEED_<id>` is the
seed's; one that names none could be a flake and is listed apart (SEL-169's attribution rule, seeds.py).

Usage: python attribute.py <junit.xml> <seed id>
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET


def main(junit: str, sid: str) -> int:
    named, unnamed = {}, {}
    for tc in ET.parse(junit).getroot().iter("testcase"):
        bad = [c for c in tc if c.tag in ("failure", "error")]
        if not bad:
            continue
        parts = (tc.get("classname") or tc.get("name", "")).split(".")
        mod = next((i for i, p in enumerate(parts) if p.startswith("test_")), None)
        f = "/".join(parts[:mod + 1]) + ".py" if mod is not None else "?"
        text = " ".join((c.get("message") or "") + (c.text or "") for c in tc)
        target = named if f"SEL169_SEED_{sid}" in text else unnamed
        target[f] = target.get(f, 0) + 1
    print(f"files whose failures name SEL169_SEED_{sid}: {len(named)}")
    for f, n in sorted(named.items()):
        print(f"  {f}: {n} case(s)")
    print(f"files with a failure naming no seed: {len(unnamed)}")
    for f, n in sorted(unnamed.items()):
        print(f"  {f}: {n} case(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
