"""SEL-268 (AD-034 ADDENDUM 43, filing 499060fd): a re-record keeps the reach a faster run dropped from code that did
not change.

`cc_tasks/2026-12-20_SEL-268_filing_499060fd_is_answered_a_re_record_keeps_the_reach_a_faster_run_dropped_from_unchanged_code.md`.
Squiddy's 4 units lost `kitpass.py::_group_rss` and `::count_outcomes` from their rows when a faster host ended their
nested run before the 60 s heartbeat that calls them (squiddy `docs/evidence/sq235/recorded_vs_committed.md`). The
scaffold here is SEL-175's, with one unit (`tests/test_d.py`) that reaches `pkg/clock.py::beat` only when
`SEL268_BEAT=1`, as the heartbeat is reached only on a slow host. These tests run the recorder for real:

- a second recording on unchanged code that reaches one function fewer keeps it, and the table says it carried it;
- the pair is dropped when its file changed since the previous recording, or the unit's own test file changed, or
  the previous table was made by another recorder version;
- when nothing was dropped the rows are those of a table built without the previous one.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175

BEAT_ENV = "SEL268_BEAT"
#: `beat` runs only when the environment says the "timer fired"; `run_once` always runs.
CLOCK = ("import os\n\n\ndef beat():\n    return 7\n\n\n"
         "def run_once():\n    if os.environ.get('" + BEAT_ENV + "') == '1':\n        beat()\n    return 1\n")
TEST_D = "from pkg.clock import run_once\n\n\ndef test_d():\n    assert run_once() == 1\n"
PAIR = ("pkg/clock.py", "beat")


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    # SEL-175's `_clean_env`, which a fixture of another module cannot share: the units are real pytest processes.
    for k in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER", "PYTEST_XDIST_TESTRUNUID", "PYTEST_CURRENT_TEST"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv(S175.RAN_LOG_ENV, str(tmp_path / "ran.log"))
    monkeypatch.setenv("SEL175_TEST_SLEEP", "0")
    monkeypatch.setenv(BEAT_ENV, "1")


def make_repo(tmp_path: Path) -> Path:
    repo = S175.make_repo(tmp_path)
    (repo / "pkg" / "clock.py").write_text(CLOCK, encoding="utf-8")
    (repo / "tests" / "test_d.py").write_text(TEST_D, encoding="utf-8")
    S175.git(repo, "add", "-A")
    S175.git(repo, "commit", "-qm", "clock")
    return repo


def commit_change(repo: Path, rel: str, text: str, msg: str) -> str:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8")
    S175.git(repo, "add", "-A")
    S175.git(repo, "commit", "-qm", msg)
    return S175.git(repo, "rev-parse", "HEAD")


def build(repo: Path, tmp_path: Path, name: str, previous=None) -> GR.Table:
    """One recording of `repo`'s HEAD and its table, the previous table given or not."""
    out = tmp_path / f"out_{name}"
    got = GR.record(repo, out, S175.rcfg(), {}, primary=None, env_primary=repo, say=lambda s: None)
    assert got["failures"] == 0 and not got["failing_tests"], got
    return GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / f"{name}.json.gz", units=got["units"],
                                    commit=got["commit"], rcfg=S175.rcfg(), copies={}, source="test",
                                    previous=previous, tree=repo)


def doc_of(table: GR.Table) -> dict:
    with gzip.open(table.path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def test_the_scheduled_run_keeps_a_pair_a_faster_run_dropped_from_unchanged_code_and_says_so(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    # SEL-297 (AD-034-R73): each run here draws the whole map, as every run did before.
    monkeypatch.setitem(GP.DEFAULTS, "reach_redraw_s", 0)
    first = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: slow host")
    assert first["reach"]["outcome"] == GATE.REACH_RECORDED and first["reach"]["committed"]
    assert GR.read_table(repo / S175.TABLE).by_func[PAIR] == {"tests/test_d.py"}
    # Main moves by a file no unit reaches; this recording's host is "fast": the timer never fires.
    commit_change(repo, "data/more.txt", "more\n", "unrelated")
    monkeypatch.setenv(BEAT_ENV, "0")
    second = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: fast host")
    assert second["reach"]["outcome"] == GATE.REACH_RECORDED and second["reach"]["committed"], second["reach"]
    table = GR.read_table(repo / S175.TABLE)
    assert table.by_func[PAIR] == {"tests/test_d.py"}, "the faster run's drop narrowed the table"
    assert table.units["tests/test_d.py"]["carried"] == {"pkg/clock.py": ["beat"]}
    assert table.carried_pairs == 1
    assert second["reach"]["carried_pairs"] == 1
    events = S175._reach_events(repo)
    assert events[-1]["carried_pairs"] == 1
    assert "1 (file, function) pair(s) carried" in S175.git(repo, "log", "-1", "--format=%s", "main")


def test_a_pair_whose_file_changed_since_the_previous_recording_is_dropped(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    prev = build(repo, tmp_path, "prev")
    assert prev.by_func[PAIR] == {"tests/test_d.py"}
    commit_change(repo, "pkg/clock.py", CLOCK + "\n\ndef other():\n    return 8\n", "clock changed")
    monkeypatch.setenv(BEAT_ENV, "0")
    table = build(repo, tmp_path, "next", previous=prev)
    assert PAIR not in table.by_func
    assert "carried" not in table.units["tests/test_d.py"] and table.carried_pairs == 0


def test_a_pair_is_dropped_when_the_units_own_test_file_changed(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    prev = build(repo, tmp_path, "prev")
    commit_change(repo, "tests/test_d.py", TEST_D + "\n\ndef test_d2():\n    assert True\n", "test changed")
    monkeypatch.setenv(BEAT_ENV, "0")
    table = build(repo, tmp_path, "next", previous=prev)
    assert PAIR not in table.by_func and table.carried_pairs == 0


def test_a_previous_table_of_another_recorder_version_carries_nothing(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    prev = build(repo, tmp_path, "prev")
    doc = doc_of(prev)
    GR.write_table(tmp_path / "other.json.gz", commit=doc["commit"], recorder="other", copies={},
                   code_roots=doc["code_roots"], test_roots=doc["test_roots"], units=doc["units"], source="other")
    other = GR.read_table(tmp_path / "other.json.gz")
    commit_change(repo, "data/more.txt", "more\n", "unrelated")
    monkeypatch.setenv(BEAT_ENV, "0")
    table = build(repo, tmp_path, "next", previous=other)
    assert PAIR not in table.by_func and table.carried_pairs == 0
    assert doc_of(table)["carry"]["reason"].startswith("recorder_changed")


def test_when_nothing_was_dropped_the_rows_equal_a_table_built_without_the_previous_one(tmp_path):
    repo = make_repo(tmp_path)
    prev = build(repo, tmp_path, "prev")
    commit_change(repo, "data/more.txt", "more\n", "unrelated")
    with_prev = build(repo, tmp_path, "with", previous=prev)
    without = GR.table_from_checkpoint(tmp_path / "out_with" / GR.CHECKPOINT, tmp_path / "without.json.gz",
                                       units=sorted(with_prev.units), commit=with_prev.commit, rcfg=S175.rcfg(),
                                       copies={}, source="test")
    assert with_prev.units == without.units and with_prev.carried_pairs == 0
    assert doc_of(with_prev)["carry"] == {"from": prev.commit, "pairs": 0, "units": 0, "reason": None}
    assert "carry" not in doc_of(without)
