"""SEL-237: write the accept YAMLs for AD-038-R56 and R57 from the note's exact lines (AD-033-R3)."""
import re
import sys
from pathlib import Path

import yaml

WT = Path("/Users/brock/GitHub/seldon/.claude/worktrees/typed-sparking-hippo")
NOTE = "docs/design/AD-038_ADDENDUM_28_a_usage_limit_hold_is_tried_at_an_interval_and_one_stop_file_stops_every_dispatcher.md"
lines = (WT / NOTE).read_text(encoding="utf-8").splitlines()
TASK = "cc_tasks/2026-12-13_SEL-237_a_usage_limit_hold_is_tried_at_an_interval_and_retired_when_a_launch_i.md"


def block(label):
    start = next(i for i, ln in enumerate(lines) if ln.startswith(f"- **{label}. "))
    end = start + 1
    while end < len(lines) and lines[end].startswith("  "):
        end += 1
    return start + 1, end, lines[start:end]


def statement(first):
    m = re.match(r"- \*\*AD-038-R\d+\. (.*)\.\*\*$", first)
    return m.group(1)


consumers = {
    "AD-038-R56": [TASK, "seldon/core/usage_limit.py", "seldon/core/redrive.py", "seldon/commands/dispatch.py",
                   "seldon/commands/dispatch_worktree.py", "models/registry.yaml",
                   "tests/test_a_usage_limit_hold_is_tried_and_retired.py"],
    "AD-038-R57": [TASK, "seldon/core/usage_limit.py", "seldon/core/dispatch.py", "seldon/commands/dispatch.py",
                   "tests/test_one_stop_file_stops_every_dispatcher.py"],
}
reasons = {
    "AD-038-R56": ("SEL-237 (DIAG-010 conditions 1 and 2): the record of 2026-12-12T08:40Z held every dispatcher to "
                   "22:10Z after the plan was reset before 17:15Z, the provider's resetsAt did not move, and OODA-382 "
                   "stayed blocked to 2026-12-19; a refused launch bills 0 tokens (before.md); circuit breaker half-open "
                   "state (Nygard, requires verification) as squiddy R-275"),
    "AD-038-R57": ("SEL-237 (DIAG-010 condition 4): the record was used as the machine's pause 2026-12-12T23:58Z to "
                   "2026-12-13T02:32Z (factory FCT-24 lines 112-113); once R56 retires it on a served trial it cannot "
                   "be one; factory's d729bb17 asks for a supported command that clears the record and says so"),
}
for label in ("AD-038-R56", "AD-038-R57"):
    a, b, body = block(label)
    rec = {"id": f"seldon:{label}", "kind": "decision", "status": "accepted", "statement": statement(body[0]),
           "reason": reasons[label],
           "receipts": [NOTE, "docs/evidence/usage_limit_trial/before.md",
                        "docs/evidence/diag010/evidence.md"],
           "source": {"path": NOTE, "lines": [a, b], "text": "\n".join(body) + "\n"},
           "scope": ["seldon"], "rationale": {"path": NOTE, "anchor": label}, "consumer": consumers[label]}
    out = Path(f"/tmp/sel237/{label}.yaml")
    out.write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True, width=10000), encoding="utf-8")
    print(out, a, b)
