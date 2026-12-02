"""SEL-103 Part B step 2, read-only: what `seldon events cut-over` reads of a repository's linked worktrees before it
moves the store (`event_ref.kept_trees`). For each: how many of its tracked store's lines main's store lacks (the
cut-over refuses on any), and whether its branch changed the store since its merge base (a rebase of it onto the
cut-over commit stops on a modify/delete; AD-040 ADDENDUM 02 section 3). Writes nothing.

Usage (from a seldon checkout, the branch's code first on the path):
    PYTHONPATH=<checkout> python docs/evidence/sel103/kept_trees.py <primary checkout> > docs/evidence/sel103/kept_trees.txt
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

from seldon.core import event_ref as ER


def main(primary: str) -> int:
    rows = ER.kept_trees(Path(primary))
    print(f"read {datetime.now(timezone.utc).isoformat(timespec='seconds')} in {Path(primary).name}")
    print(f"{'missing':>7}  {'changes store':>13}  branch")
    for tree, missing, touches in rows:
        print(f"{missing:7d}  {'yes' if touches else 'no':>13}  {tree['branch']}  ({tree['path'].name})")
    print(f"{len(rows)} linked worktree(s); {sum(n for _t, n, _x in rows)} line(s) main's store lacks; "
          f"{sum(1 for *_x, t in rows if t)} branch(es) change the store")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
