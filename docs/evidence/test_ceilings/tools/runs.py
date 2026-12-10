"""SEL-215 Part A step 3, zero tokens: every test run a seldon `gate_run` record's JUnit holds, since a date.

Read-only. Reads the event store (`<primary>/.git/seldon/events.jsonl`), takes each `gate_run` at or after <since>,
follows `per_test.processes[].junit.path` (relative to the primary checkout when not absolute), and writes one JSON
line per test case to <out>: the gate's time, run id, task, tier, call site, commit, tree, load (`load1_start`,
`load1_end`, `cpu_count`), and the test's file, name, outcome, seconds and failure message (first 400 characters).
Prints how many gate records there were, how many named a JUnit, and how many of those files were on disk.

    python docs/evidence/test_ceilings/tools/runs.py <primary checkout> <since ISO> <out.jsonl>
"""
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def outcome(case):
    for kind in ("failure", "error"):
        el = case.find(kind)
        if el is not None:
            return kind, ((el.get("message") or "") + " " + (el.text or ""))[:400]
    if case.find("skipped") is not None:
        return "skipped", ""
    return "pass", ""


def test_key(case):
    cls, name = case.get("classname", ""), case.get("name", "")
    parts = cls.split(".")
    # classname is tests.test_x or tests.test_x.TestClass
    mod = next((p for p in parts if p.startswith("test_") or p.startswith("sel") or p.endswith("_test")), parts[-1])
    rest = parts[parts.index(mod) + 1:] if mod in parts else []
    return f"{mod}.py", "::".join(rest + [name])


def main() -> int:
    primary, since, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    store = primary / ".git" / "seldon" / "events.jsonl"
    n = Counter()
    with out.open("w", encoding="utf-8") as w:
        for line in store.open(encoding="utf-8", errors="replace"):
            if '"gate_run"' not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                n["unparsable"] += 1
                continue
            if e.get("event_type") != "gate_run" or (e.get("timestamp") or "") < since:
                continue
            p = e.get("payload") or {}
            n["gate_run"] += 1
            procs = (p.get("per_test") or {}).get("processes") or []
            paths = [((q.get("junit") or {}).get("path")) for q in procs if (q.get("junit") or {}).get("path")]
            if not paths:
                n["no_junit_named"] += 1
                continue
            n["junit_named"] += 1
            found_any = False
            for jp in paths:
                path = Path(jp) if Path(jp).is_absolute() else primary / jp
                if not path.is_file():
                    n["junit_missing_file"] += 1
                    continue
                try:
                    root = ET.parse(path).getroot()
                except ET.ParseError:
                    n["junit_unreadable"] += 1
                    continue
                found_any = True
                for case in root.iter("testcase"):
                    o, msg = outcome(case)
                    f, t = test_key(case)
                    w.write(json.dumps({
                        "ts": e["timestamp"], "run_id": p.get("run_id"), "task": (p.get("task_id") or "")[:8],
                        "tier": p.get("tier"), "call_site": p.get("call_site"), "commit": p.get("commit"),
                        "tree": p.get("tree"), "dirty": p.get("dirty"), "gate_outcome": p.get("outcome"),
                        "load1_start": p.get("load1_start"), "load1_end": p.get("load1_end"),
                        "cpu_count": p.get("cpu_count"), "tests_run": p.get("tests_run"),
                        "file": f, "test": t, "outcome": o, "seconds": float(case.get("time") or "nan"),
                        "message": msg}) + "\n")
                    n["cases"] += 1
            n["gate_with_junit_on_disk"] += found_any
    print(json.dumps(dict(n), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
