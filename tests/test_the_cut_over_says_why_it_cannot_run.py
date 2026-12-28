"""SEL-345 Part B (AD-040-R5): the event-store cut-over in a project with no dispatcher refuses in words.

`cc_tasks/2026-12-27_SEL-345_filings_315b0420_and_b25650cd_are_answered_a_main_red_issue_closes_whe.md`, from factory's
filing `b25650cd`. The command takes its lease, stop file and branch from the `dispatch:` block. Without one the dry
run listed every step and exited 0, and the real command died with a `DispatchConfigError` traceback.
"""
from __future__ import annotations

import pytest
import yaml

from tests.dispatch_scaffold import git
from tests.test_sel103_cut_over import STORE, _cut, _placement, _tracked_project, _unchanged

DRY = [[], ["--dry-run"]]


def _edit(p, change) -> None:
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    change(cfg)
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    git(p, "commit", "-q", "--no-verify", "-am", "test: edit seldon.yaml")


def _head(p) -> str:
    return git(p, "rev-parse", "HEAD").stdout.strip()


def _refused(res) -> str:
    """The one line the command said, which is all it said. A traceback would have raised in `run_cli`."""
    assert res.exit_code == 1, res.output
    (line,) = res.output.strip().splitlines()
    assert line.startswith("Error: cut-over refused: "), line
    return line


@pytest.mark.parametrize("dry", DRY, ids=["real", "dry-run"])
def test_a_project_with_no_dispatcher_keeps_its_tracked_store(tmp_path, dry):
    p = _tracked_project(tmp_path)
    _edit(p, lambda cfg: cfg.pop("dispatch"))
    head = _head(p)
    line = _refused(_cut(p, *dry))
    assert "no `dispatch:` block" in line and "stays tracked" in line and "seldon dispatch adopt" in line, line
    _unchanged(p, head)
    assert git(p, "status", "--porcelain").stdout == ""


@pytest.mark.parametrize("dry", DRY, ids=["real", "dry-run"])
def test_the_way_back_refuses_the_same_way_and_leaves_the_store_where_it_is(tmp_path, dry):
    p = _tracked_project(tmp_path)
    assert _cut(p).exit_code == 0
    _edit(p, lambda cfg: cfg.pop("dispatch"))
    head = _head(p)
    line = _refused(_cut(p, "--back", *dry))
    assert "no `dispatch:` block" in line and "seldon dispatch adopt" in line, line
    assert "stays tracked" not in line, "the store is not tracked here"
    assert _head(p) == head and _placement(p) == "common_dir" and not (p / STORE).exists()
    assert git(p, "status", "--porcelain").stdout == ""


@pytest.mark.parametrize("dry", DRY, ids=["real", "dry-run"])
def test_a_dispatch_block_that_does_not_load_is_refused_with_its_own_reason(tmp_path, dry):
    p = _tracked_project(tmp_path)
    _edit(p, lambda cfg: cfg["dispatch"].pop("lease_file"))
    head = _head(p)
    assert "lease_file" in _refused(_cut(p, *dry))
    _unchanged(p, head)
