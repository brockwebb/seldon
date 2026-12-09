"""DIAG-004, read-only. How factory's register reads each `**Failure class:**` line that names kind:refused:dirty_tree,
and what its lookup answers for the names a dirty-tree refusal actually carries."""
import subprocess
import sys
from pathlib import Path

FACTORY = Path("/Users/brock/GitHub/factory")
sys.path.insert(0, str(FACTORY / "scripts"))
import failure_classes as fc  # noqa: E402

FILES = [
    "/Users/brock/GitHub/seldon/cc_tasks/2026-12-05_SEL-149_a_filing_whose_commit_did_not_happen_leaves_no_registered_uncommitted_file_and_the_cause_of_factorys_dirty_tree_of_2026_12_05_is_confirmed_first.md",
    "/Users/brock/GitHub/seldon/cc_tasks/2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149.md",
    "/Users/brock/GitHub/factory/cc_tasks/2026-12-06_FAC-321_factorys_event_store_leaves_the_working_tree_by_the_cut_over_seldon_built.md",
    "/Users/brock/GitHub/factory/cc_tasks/2026-12-09_FAC-330_the_tick_writes_and_commits_the_grants_and_its_own_for_operator_items.md",
]
for f in FILES:
    text = Path(f).read_text()
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("**Failure class:**"):
            print(f"\n{Path(f).name[:30]} line {n} ({len(line)} chars)")
            print("  text:", line[:400])
            try:
                parsed = fc.parse_line(text)
            except Exception as exc:
                parsed = f"parse_line raised {type(exc).__name__}: {exc}"
            print("  parse_line:", parsed)

print("\nLINE_RE:", getattr(fc, "LINE_RE", None).pattern if getattr(fc, "LINE_RE", None) else "n/a")

for key in ["dirty_tree", "refused:dirty_tree", "kind:dirty_tree", "kind:stuck:dirty_tree", "stuck:dirty_tree:event_log",
            "kind:stuck:dirty_tree:event_log", "kind:stuck:dirty_tree:other"]:
    r = subprocess.run(["/opt/anaconda3/bin/python", "scripts/failure_classes.py", "lookup", key], cwd=FACTORY,
                       capture_output=True, text=True)
    print(f"\n=== lookup {key} (exit {r.returncode})")
    print((r.stdout + r.stderr)[:900])
