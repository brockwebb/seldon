"""SEL-073 Part B: the reconcile block is validated, and the docs say what ships (REVIEW-003 F-06, F-07, F-08, F-16,
F-17, F-18).

`cc_tasks/2026-11-29_SEL-073_the_guard_reports_its_unreached_spellings_the_reconcile_block_is_validated_and_the_readme_says_what_ships.md`;
governing AD-038-R50 (the reconciler's Desktop writes), AD-038-R20 (a committed task file is registered), the
constitution's section 4 (fail loud). In-repo precedent for F-06: SEL-065's `stations.load_stations_config`.

* F-06: `reconcile.desktop_quiet_s` refuses NaN and inf, and the `reconcile:` block refuses an unknown key.
* F-07: the quiet period is read only when `desktop_write` is asked about, so a bad value cannot stop the merge
  round's event-store commit.
* F-08: c7's unreconciled rows name every dirty path and the configuration error, not nothing.
* F-16: a base task file the reconciler commits is registered under the same lease, or its refusal is printed.
* F-17: README's Current State says what ships. F-18: seldon.yaml carries a `deletable:` example that loads.
"""
from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path

import pytest
import yaml

from seldon.core import desktop_commit as DC
from seldon.core import reconcile as R

ROOT = Path(__file__).resolve().parents[1]
STORE = "seldon_events.jsonl"


def _git(p: Path, *a, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=p, check=check, capture_output=True, text=True)


def _age(p: Path, rel: str, seconds: float = 3600 * 24) -> None:
    t = time.time() - seconds
    os.utime(p / rel, (t, t))


@pytest.fixture
def repo(tmp_path):
    p = tmp_path / "proj"
    (p / "docs" / "design").mkdir(parents=True)
    _git(p, "init", "-q", "-b", "main")
    _git(p, "config", "user.email", "t@t")
    _git(p, "config", "user.name", "t")
    (p / STORE).write_text("", encoding="utf-8")
    (p / "src.py").write_text("x = 1\n", encoding="utf-8")
    _git(p, "add", "-A")
    _git(p, "commit", "-q", "-m", "init")
    return p


def _cfg(block) -> dict:
    return {"event_store": {"path": STORE}, "desktop_commit": {"paths": ["docs/design/"],
                                                               "scan": {"command": ["true"]}},
            "reconcile": block}


def _append_event(p: Path) -> None:
    from seldon.core.events import append_event, make_event
    append_event(p, make_event("artifact_updated", "dispatcher", "accepted", {"artifact_id": "a1"}))


# ================================================================== F-06: NaN, inf and unknown keys are refused

@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")], ids=["nan", "inf", "-inf"])
def test_part_b_a_non_finite_quiet_period_is_refused(bad):
    with pytest.raises(R.ReconcileConfigError, match="reconcile.desktop_quiet_s"):
        R.desktop_quiet_s({"reconcile": {"desktop_quiet_s": bad}})


def test_part_b_a_nan_written_in_yaml_is_refused():
    """YAML's own spelling: `.nan` and `.inf` load as floats."""
    for text in ("reconcile: {desktop_quiet_s: .nan}", "reconcile: {desktop_quiet_s: .inf}"):
        with pytest.raises(R.ReconcileConfigError):
            R.desktop_quiet_s(yaml.safe_load(text))


def test_part_b_an_unknown_reconcile_key_is_refused_not_read_as_the_default():
    """REVIEW-003 F-06 as reported: `desktop_quiet_seconds: 5` read as the 600 s default."""
    with pytest.raises(R.ReconcileConfigError, match="desktop_quiet_seconds"):
        R.desktop_quiet_s({"reconcile": {"desktop_quiet_seconds": 5}})
    with pytest.raises(R.ReconcileConfigError, match="unknown"):
        R.desktop_quiet_s({"reconcile": {"desktop_quiet_s": 60, "typo": 1}})


@pytest.mark.parametrize("good", [0, 60, 600.0])
def test_part_b_a_finite_quiet_period_is_still_read(good):
    assert R.desktop_quiet_s({"reconcile": {"desktop_quiet_s": good}}) == good
    assert R.desktop_quiet_s({}) == R.DESKTOP_QUIET_S_DEFAULT


# ================================================================== F-07: a bad block does not stop the journals

@pytest.mark.parametrize("block", [{"desktop_quiet_s": "x"}, {"desktop_quiet_seconds": 5}], ids=["bad_value", "unknown"])
def test_part_b_a_malformed_block_does_not_stop_the_event_store_commit(repo, block):
    _append_event(repo)
    out = R.reconcile(repo, _cfg(block), set(), classes=("event_store",))
    assert [c["class"] for c in out["commits"]] == ["event_store"], out
    assert out["commits"][0]["committed"], out
    assert _git(repo, "status", "--porcelain", "--", STORE).stdout == ""


def test_part_b_the_merge_rounds_record_commits_the_store_under_a_malformed_block(repo, capsys):
    from seldon.commands import dispatch as S
    _append_event(repo)
    got = S._record_own_lines(repo, _cfg({"desktop_quiet_s": "600"}), {"branch": "main"})
    assert got.get("committed") is True, (got, capsys.readouterr())
    assert _git(repo, "status", "--porcelain", "--", STORE).stdout == ""


def test_part_b_a_full_pass_still_refuses_a_malformed_block(repo):
    """The control: a pass that asks about every class reads the block first and fails loud (SEL-069)."""
    _append_event(repo)
    with pytest.raises(R.ReconcileConfigError):
        R.reconcile(repo, _cfg({"desktop_quiet_s": "x"}), set())
    assert _git(repo, "status", "--porcelain", "--", STORE).stdout.strip()


def test_part_b_a_desktop_write_is_not_classified_when_desktop_write_is_not_asked(repo):
    (repo / "docs" / "design" / "AD-009_x.md").write_text("# x\n", encoding="utf-8")
    _age(repo, "docs/design/AD-009_x.md")
    got = R.classify(repo, _cfg({"desktop_quiet_s": "x"}), set(), classes=("event_store",))
    assert "desktop_write" not in got["classes"], got
    assert [u["path"] for u in got["unreconciled"]] == ["docs/design/AD-009_x.md"], got


# ================================================================== F-08: c7 names the paths and the error

def test_part_b_c7_names_every_dirty_path_and_the_configuration_error(repo, monkeypatch):
    from seldon.commands import dispatch as S
    monkeypatch.setattr(S, "_registered_files", lambda driver, database: set())
    (repo / "src.py").write_text("x = 2\n", encoding="utf-8")
    _append_event(repo)
    rows = S._unreconciled(repo, _cfg({"desktop_quiet_seconds": 5}), None, None,
                           {"commits": [], "unreconciled": [], "skipped": "config_invalid"})
    assert sorted(r["path"] for r in rows) == sorted([STORE, "src.py"]), rows
    assert all("desktop_quiet_seconds" in r["why"] and "reconcile" in r["why"] for r in rows), rows


def test_part_b_c7_rows_are_unchanged_for_a_valid_block(repo, monkeypatch):
    from seldon.commands import dispatch as S
    monkeypatch.setattr(S, "_registered_files", lambda driver, database: set())
    (repo / "src.py").write_text("x = 2\n", encoding="utf-8")
    rows = S._unreconciled(repo, _cfg({"desktop_quiet_s": 60}), None, None, None)
    assert rows == [{"path": "src.py", "why": "not machine-written governed state"}], rows


# ================================================================== F-16: a committed task file is registered

TASK = """# CC Task — {stem}

**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Spend:** zero model calls.
**Network:** none.
**Dispatch:** hand (the operator, from the primary checkout)
**Parts:** A 1.00.

## 1. Do the thing.
"""


@pytest.fixture
def proj(tmp_path, monkeypatch, neo4j_available, clean_test_db):
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import git, make_project
    for var in D.API_KEY_VARS:
        monkeypatch.setenv(var, "x")
        monkeypatch.delenv(var)
    p = make_project(tmp_path)
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    cfg["desktop_commit"] = {"roots": {"cc_tasks/": "task"}}
    cfg["reconcile"] = {"desktop_quiet_s": 60}
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    git(p, "commit", "-q", "-m", "desktop_commit allowlist", "--", "seldon.yaml")
    return p


def _source_files(driver) -> set:
    from tests.dispatch_scaffold import NEO4J_DB
    with driver.session(database=NEO4J_DB) as s:
        return {r["f"] for r in s.run("MATCH (t:ResearchTask) RETURN t.source_file AS f")}


def test_part_b_a_task_file_the_reconciler_commits_is_registered_under_the_lease(proj, neo4j_driver):
    rel = "cc_tasks/2026-11-29_desktop_left_this.md"
    (proj / rel).write_text(TASK.format(stem="desktop_left_this"), encoding="utf-8")
    _age(proj, rel)
    cfg = yaml.safe_load((proj / "seldon.yaml").read_text(encoding="utf-8"))
    out = R.reconcile(proj, cfg, set())
    rec = [c for c in out["commits"] if c["class"] == "desktop_write"]
    assert rec and rec[0]["committed"], out
    assert [r["path"] for r in rec[0]["registered"]] == [rel], rec
    assert rel in _source_files(neo4j_driver)


def test_part_b_a_refused_registration_is_printed_by_the_pass(proj, neo4j_driver, capsys):
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import NEO4J_DB
    rel = "cc_tasks/2026-11-29_no_headers.md"
    (proj / rel).write_text("# no headers\n", encoding="utf-8")
    _age(proj, rel)
    config = yaml.safe_load((proj / "seldon.yaml").read_text(encoding="utf-8"))
    out = S._reconcile(proj, config, D.load_dispatch_config(proj), neo4j_driver, NEO4J_DB)
    rec = [c for c in out["commits"] if c["class"] == "desktop_write"]
    assert rec and rec[0]["committed"] and rec[0]["unregistered"], out
    text = capsys.readouterr()
    assert f"desktop_write_unregistered: {rel} is committed and NOT registered" in text.err, text
    assert _git(proj, "ls-files", "--error-unmatch", "--", rel, check=False).returncode == 0


def test_part_b_a_graph_that_fails_a_query_is_an_unregistered_row_not_a_crash(repo, monkeypatch):
    """The commit has landed; a registration that raises (the driver connects lazily) must not hide it."""
    def boom(*a, **k):
        raise OSError("graph went away")
    monkeypatch.setattr(DC, "register_committed_tasks", boom)
    reg, unreg = R._register_committed(repo, {}, ["cc_tasks/2026-11-29_t.md", "docs/design/AD-001_x.md"])
    assert reg == [] and [u["path"] for u in unreg] == ["cc_tasks/2026-11-29_t.md"], unreg
    assert "graph went away" in unreg[0]["refusal"]


# ================================================================== F-17: the README says what ships

def _current_state() -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return text.split("## Current State", 1)[1].split("\n## ", 1)[0]


def test_part_b_the_readme_does_not_call_shipped_work_future():
    section = _current_state()
    assert "Phase A (active)" not in section and "Phase D (future)" not in section, section
    assert "Neo4j" in section and "required" in section
    assert "max_parallel" in section and "Parallel dispatch is built" in section


def test_part_b_every_command_the_readme_names_ships():
    import click

    from seldon.cli import main as cli
    names = set(re.findall(r"`seldon ([a-z][a-z-]*)", _current_state()))
    assert names, "the section names the commands that ship"
    # SEL-082 (REVIEW-006 F-08): `cli.commands` on SEL-079's LazyGroup holds only the commands loaded so far, so this
    # failed when run alone; `list_commands` is Click's enumeration of every registered name.
    shipped = set(cli.list_commands(click.Context(cli)))
    assert names <= shipped, sorted(names - shipped)


# ================================================================== F-18: a deletable example that loads

def test_part_b_seldon_yaml_carries_a_deletable_example_that_loads(tmp_path):
    text = (ROOT / "seldon.yaml").read_text(encoding="utf-8")
    body = text.split("# example-begin", 1)[1].split("# example-end", 1)[0]
    lines = [ln.split("#", 1)[1] for ln in body.splitlines()[1:] if ln.strip().startswith("#")]
    block = yaml.safe_load("\n".join(ln[1:] if ln.startswith(" ") else ln for ln in lines))
    assert block.get("deletable"), block
    s = DC.settings(tmp_path, {"desktop_commit": {**block, "scan": {"command": ["true"]}}})
    assert s.deletable == block["deletable"]
    # Inside the desktop_commit block, so a reader finds it beside the keys it extends.
    head = text.split("# example-begin", 1)[0]
    assert head.rfind("\ndesktop_commit:") > head.rfind("\nreconcile:")
