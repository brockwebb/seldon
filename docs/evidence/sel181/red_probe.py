"""SEL-181 Part A step 1: the readers' behaviour on a scratch worktree, run on the code before and after the fix.

A scratch repository `proj` with `max_parallel: 2` and a linked worktree under `.claude/worktrees/`; one accepted record
anchored at AD-037-R9 scoped `[proj]`. Prints the findings and the opt-in for the worktree's `seldon.yaml`.
Usage: python docs/evidence/sel181/red_probe.py   (imports the `seldon` package of the tree it sits in)"""
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from seldon.core import qc, stations  # noqa: E402

LINE = ("last 7 days: 40 launch(es), wait median 3.4 h, p80 6.1 h, 2 over 24 h; 30 merged, "
        "3 merge-blocked (9% of finishes)")


def run(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True,
                   capture_output=True)


with tempfile.TemporaryDirectory() as d:
    repo = Path(d) / "proj"
    repo.mkdir()
    run(repo, "init", "-q", "-b", "main")
    block = {"enabled": True, "max_parallel": 2}
    (repo / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": block}))
    run(repo, "add", "seldon.yaml")
    run(repo, "commit", "-q", "-m", "seed")
    wt = repo / ".claude" / "worktrees" / "gentle-splashing-knuth"
    run(repo, "worktree", "add", "-q", "-b", "w", str(wt))
    data = {"rationale": {"anchor": "AD-037-R9"}, "scope": ["proj"], "statement": LINE, "date": "2026-12-01"}
    recs = [SimpleNamespace(id="seldon:OPT-PROJ", status="accepted", get=data.get)]
    findings = qc.parallel_findings(wt / "seldon.yaml", qc.parallel_readings(recs))
    stations.stations_live = lambda: {"all": True}
    qc.parallel_records = lambda project_dir, config: recs
    print("seldon package:", Path(qc.__file__).resolve().parents[2].name)
    print("worktree findings:", [f.replace(str(Path(d).resolve()), "<tmp>").replace(d, "<tmp>") for f in findings])
    print("worktree opted in:", qc.parallel_opted_in(wt, {"dispatch": block}))
