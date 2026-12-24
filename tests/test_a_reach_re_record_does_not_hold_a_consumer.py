"""SEL-218 Part A step 3 (AD-037 ADDENDUM 16, Amendment 16.1 of AD-037-R17): the scheduled run's re-record of the reach
table does not hold a consumer for its recording, and still holds it while the table is copied into the primary and
committed.

`cc_tasks/2026-12-10_SEL-218_filing_d59d94e1_is_answered_a_consumer_s_pass_is_held_on_its_producer.md`. Before this
change `run_scheduled` called `record_reach` after the gate's `gate` phase was put back, so the lease read `pass` for
the whole recording (2,702.6 s on 2026-12-09) while `GR.record` wrote only its scratch directory, and every consumer's
pass that read the lease meanwhile was refused whole.

The producer here is a small git repository whose pass lease this process holds, as the producer's dispatcher does;
the consumer is a sibling project that names the producer in its environment. The recorder and the table builder are
replaced by probes that ask station (a) what it would say at that moment; the copy and the commit are the real ones,
with `commit_paths` wrapped to ask the same question while it commits.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_gate as GATE
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core import stations as S

TABLE = "reach/table.json.gz"
LEASE = ".seldon/dispatch.lock"
RECORD = {"code_roots": ["pkg", "tests"], "copy_roots": [], "test_roots": ["tests"], "unit_glob": "test_*.py",
          "unit_command": "{python} -m pytest {unit} -q -p no:cacheprovider --junitxml={junit}",
          "workers": 1, "pilot": 1, "progress_s": 1, "unit_timeout_s": 60, "wall_ceiling_s": 600, "retries": 1,
          "exclude": [".git", ".seldon"], "scratch": ".seldon/reach_record"}


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def _producer(tmp_path: Path) -> Path:
    r = tmp_path / "prod"
    (r / "pkg").mkdir(parents=True)
    (r / "pkg" / "core.py").write_text("X = 1\n", encoding="utf-8")
    (r / "tests").mkdir()
    (r / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
    (r / ".gitignore").write_text(".seldon/\nlogs/\n__pycache__/\n", encoding="utf-8")
    cmap = {"table": TABLE, "copies": {}, "forced": [], "source_readers": {}, "max_age_s": 86400, "record": RECORD}
    (r / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": {"gate_command": "true", "gate": {
        "slices": [{"name": "docs", "paths": ["docs/**"], "tests": "none"}], "test_command": "true {tests}",
        "coverage_map": cmap}}}), encoding="utf-8")
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "init")
    return r


def _consumer(tmp_path: Path) -> tuple[Path, dict]:
    c = tmp_path / "cons"
    c.mkdir()
    (c / "kit.yaml").write_text(yaml.safe_dump({"environment_packages": ["prod"]}), encoding="utf-8")
    return c, {"environment_ref": "kit.yaml#environment_packages"}


def _cfg(repo: Path) -> dict:
    doc = yaml.safe_load((repo / "seldon.yaml").read_text())["dispatch"]
    return {"branch": "main", "gate_command": "true", "log_dir": "logs/dispatch", "gate_timeout_s": 120,
            "worktree_links": [], "lease_file": LEASE, "notify_timeout_s": 30, "notify": "true",
            "gate": GP.load_gate_config(doc["gate"], "true")}


class _Table:
    units = ["tests/test_a.py"]
    by_func = {("pkg/core.py", "<module>"): {"tests/test_a.py"}}
    carry = None          # the real Table's carry block (SEL-268): None, a re-record with nothing to compare
    carried_pairs = 0     # SEL-268: no (file, function) pair carried from unchanged code
    refused_rows: dict = {}   # SEL-289: no test file left out


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The producer with its pass lease held by this process, the consumer, and a `seen` list each probe appends
    `(stretch, premise)` to."""
    prod = _producer(tmp_path)
    cons, scfg = _consumer(tmp_path)
    lease_path = prod / LEASE
    lease_path.parent.mkdir(parents=True, exist_ok=True)
    seen: list = []

    def ask(stretch: str) -> None:
        body = D.read_lease(lease_path)
        env = S.environment_premise(cons, {}, scfg, lambda repo: body if Path(repo).name == "prod" else None)
        seen.append((stretch, body.get("phase"), env))

    def record(tree, out, rcfg, copies, **kw):
        ask("recording")
        Path(out).mkdir(parents=True, exist_ok=True)
        return {"units": ["tests/test_a.py"], "ran": 1, "failures": [], "wall_s": 1.0, "recorder": "probe",
                "pilot": [], "failing_tests": [], "ceiling": False, "commit": git(prod, "rev-parse", "main")}

    def table_from_checkpoint(checkpoint, built, **kw):
        ask("building the table")
        Path(built).write_bytes(b"table")
        return _Table()

    real_commit = D.commit_paths

    def commit_paths(project_dir, paths, message, *a, **kw):
        ask("committing the table")
        return real_commit(project_dir, paths, message, *a, **kw)

    monkeypatch.setattr(GR, "record", record)
    monkeypatch.setattr(GR, "table_from_checkpoint", table_from_checkpoint)
    monkeypatch.setattr(D, "commit_paths", commit_paths)
    lease = D.Lease(lease_path).__enter__()
    try:
        yield {"prod": prod, "seen": seen, "lease": lease_path}
    finally:
        lease.__exit__(None, None, None)


def test_a_consumer_is_not_held_while_the_reach_table_is_recorded_and_is_held_while_it_is_committed(world):
    out = GATE.run_scheduled(world["prod"], _cfg(world["prod"]), "due: test")
    assert out["ok"] and out["reach"]["outcome"] == GATE.REACH_RECORDED and out["reach"]["committed"]
    by = {stretch: (phase, env) for stretch, phase, env in world["seen"]}
    assert set(by) == {"recording", "building the table", "committing the table"}

    for stretch in ("recording", "building the table"):
        phase, env = by[stretch]
        assert phase == D.PHASE_GATE, f"the lease read {phase!r} while {stretch}"
        assert env["outcome"] == "true" and env["held"] == {}, f"a consumer was held while {stretch}"
        view = env["not_holding"]["prod"]
        assert view["gate"]["call_site"] == GATE.CALL_SITE_REACH_RECORD
        assert view["gate"]["log"].endswith("progress.log"), "status reads the recorder's own progress log"

    phase, env = by["committing the table"]
    assert phase == D.PHASE_PASS, "the copy into the primary and its commit are the pass's"
    assert env["outcome"] == "false" and "prod" in env["held"]


def test_the_lease_is_back_in_pass_after_the_scheduled_run(world):
    GATE.run_scheduled(world["prod"], _cfg(world["prod"]), "due: test")
    body = D.read_lease(world["lease"])
    assert body["phase"] == D.PHASE_PASS and body["gate"] is None
