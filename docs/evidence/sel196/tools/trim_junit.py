"""SEL-196: trim each JUnit's failure, error and captured-output text to its first 400 characters, in place, so the
evidence keeps every testcase's name, time and verdict without megabytes of repeated tracebacks.

Usage: python trim_junit.py <junit.xml> [...]
"""
import sys
import xml.etree.ElementTree as ET

KEEP = 400
for path in sys.argv[1:]:
    tree = ET.parse(path)
    for el in tree.getroot().iter():
        if el.tag in ("failure", "error", "system-out", "system-err", "skipped"):
            if el.text and len(el.text) > KEEP:
                el.text = el.text[:KEEP] + f"\n[... trimmed by SEL-196 trim_junit.py from {len(el.text)} chars]"
            msg = el.get("message")
            if msg and len(msg) > KEEP:
                el.set("message", msg[:KEEP] + " [... trimmed]")
    tree.write(path, encoding="utf-8", xml_declaration=True)
