"""DIAG-008: the history of named tests over every gate's junit file in a log directory.

Read-only. For each junit file under <log dir> whose name carries `.gate.`, it finds the named test cases and prints
whether each passed, failed, errored or was skipped, its seconds, and the gate's size (tests in the file) and wall
(the newest testsuite `time`). Tests are named `<file stem>::<test name>`.

    python red_test_history.py <log dir> <since YYYYMMDD> <file stem>::<test> [...]
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def outcome(case) -> str:
    for kind in ("failure", "error", "skipped"):
        if case.find(kind) is not None:
            return kind
    return "pass"


def main() -> int:
    log_dir, since = Path(sys.argv[1]), sys.argv[2]
    wanted = [tuple(x.split("::", 1)) for x in sys.argv[3:]]
    totals = {w: {"pass": 0, "failure": 0, "error": 0, "skipped": 0} for w in wanted}
    by_size = {w: {"small": [0, 0], "whole": [0, 0]} for w in wanted}  # [ran, failed]
    for path in sorted(log_dir.glob("*.gate.*.junit.xml"), key=lambda p: re.search(r"\.gate\.(\d{8}T\d{6}Z)", p.name).group(1)):
        stamp = re.search(r"\.gate\.(\d{8}T\d{6}Z)", path.name).group(1)
        if stamp[:8] < since:
            continue
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            print(f"{stamp} UNREADABLE {path.name[:60]}: {exc}")
            continue
        cases = list(root.iter("testcase"))
        suite = next(iter(root.iter("testsuite")), None)
        wall = float(suite.get("time", "nan")) if suite is not None else float("nan")
        size = "whole" if len(cases) > 3000 else "small"
        label = re.sub(r"^\d{4}-\d{2}-\d{2}_", "", path.name.split(".gate.")[0])[:22]
        for case in cases:
            cls, name = case.get("classname", ""), case.get("name", "")
            for w in wanted:
                if cls.endswith(w[0]) and name == w[1]:
                    o = outcome(case)
                    totals[w][o] += 1
                    by_size[w][size][0] += 1
                    by_size[w][size][1] += o in ("failure", "error")
                    flag = "" if o == "pass" else "   <-- " + o.upper()
                    print(f"{stamp} {label:22s} gate tests={len(cases):5d} wall={wall:7.0f}s  {w[0][5:34]:29s} "
                          f"{float(case.get('time', 'nan')):7.1f}s {o}{flag}")
    print()
    for w in wanted:
        print(f"{w[0]}::{w[1]}\n    {totals[w]}; in whole-suite gates ran {by_size[w]['whole'][0]} failed "
              f"{by_size[w]['whole'][1]}; in smaller gates ran {by_size[w]['small'][0]} failed {by_size[w]['small'][1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
