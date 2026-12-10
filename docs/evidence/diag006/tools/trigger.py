"""DIAG-006, read-only. The three fixes the tick's trigger named (factory FAC-303, seldon SEL-160, seldon
SEL-161): each file's `**Failure class:**` line as written, whether the two seldon files hold the same text, and
whether each is a registered task in seldon's store. Writes stdout only.
    python trigger.py <seldon events.jsonl>   (through diag008's with_store.py, with STORE)
"""
import hashlib
import json
import sys
from pathlib import Path

FILES = {
    "factory:FAC-303": Path("/Users/brock/GitHub/factory/cc_tasks/2026-12-05_FAC-303_the_five_factory_tasks_refused_regate_red_behind_sel146s_red_are_redriven_once_fac300_has_made_main_green.md"),
    "seldon:SEL-160": Path("/Users/brock/GitHub/seldon/cc_tasks/2026-12-06_SEL-160_a_seldon_release_reaches_the_other_repositories_at_stated_times_after_each_ones_own_gate_has_passed_on_it.md"),
    "seldon:SEL-161": Path("/Users/brock/GitHub/seldon/cc_tasks/2026-12-06_SEL-161_a_seldon_release_reaches_the_other_repositories_at_stated_times_after_each_ones_own_gate_has_passed_on_it.md"),
}
body = {}
for ref, p in FILES.items():
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines()
    body[ref] = "\n".join(lines[1:])
    print(f"{ref}: {len(lines)} lines, sha256 of the text after its title line {hashlib.sha256(body[ref].encode()).hexdigest()[:12]}")
    for n, ln in enumerate(lines, 1):
        if ln.startswith("**Failure class:**"):
            print(f"   line {n}: {ln[:900]}")
a, b = body["seldon:SEL-160"], body["seldon:SEL-161"]
same = sum(1 for x, y in zip(a.splitlines(), b.splitlines()) if x == y)
print(f"\nSEL-160 and SEL-161 after the title line: identical {a == b}; lines equal in place {same} of "
      f"{len(a.splitlines())} and {len(b.splitlines())}")
store = sys.argv[1]
for ln, line in enumerate(open(store, encoding="utf-8"), 1):
    if "SEL-160_a_seldon_release" not in line and "SEL-161_a_seldon_release" not in line:
        continue
    try:
        e = json.loads(line)
    except ValueError:
        continue
    p = e.get("payload") or {}
    if e.get("event_type") == "artifact_created":
        src = (p.get("properties") or {}).get("source_file") or ""
        print(f"store line {ln} {e.get('timestamp', '')[:19]}Z artifact_created {str(p.get('artifact_id'))[:8]} {src[:60]}")
