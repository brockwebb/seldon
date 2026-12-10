"""Sensitivity: plant a commit_governed that takes the filing lock (2 s wait) and run the SEL-210 probe."""
import runpy, sys
from seldon.core import desktop_commit as DC, filing as F
real = DC.commit_governed
def planted(project_dir, paths, config=None, **kw):
    try:
        with F.filing_lock(project_dir, config, timeout_s=2.0, holder="planted"):
            return real(project_dir, paths, config=config, **kw)
    except F.FilingError as exc:
        return DC._refuse("planted_lock", str(exc))
DC.commit_governed = planted
sys.argv = ["probe"]
runpy.run_path(sys.argv[1] if len(sys.argv) > 1 else "docs/evidence/sel210/commit_governed_takes_no_lock.py", run_name="__main__")
