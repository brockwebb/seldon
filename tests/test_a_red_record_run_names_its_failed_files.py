"""SEL-325 (factory DIAG-044): a red whole run recorded through a project's ledger names the test files that failed.

squiddy's scheduled run of 2026-12-26T12:06Z was recorded `fail` with `failed_files: []` while the ledger line named the
one test under `payload.failing`. `dispatch.gate_record.failed_field` says where a line keeps those names. The scheduled
run (`dispatch_gate.run_record`) and the merge round's record (`dispatch_worktree._gate_by_record`) both read them; a
line that names none, or a project that does not say where they are, is recorded with the reason in words.

In process, in SEL-266's throwaway repository with a record command that appends one line.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.core import gate_plan as GP
from seldon.core import gate_record as GRec
from seldon.core.events import read_events
from tests import test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge as S266

FIELD = "payload.failing"
#: The line squiddy's kit pass wrote for 8f3f6f4cd5bf: its path starts outside the tree.
SQUIDDY = "FAILED ../squiddy/tests/test_s.py::test_s"
#: What the same ledger holds beside test names when a run measured no one kit.
ENVIRONMENT = "ENVIRONMENT CHANGED during the run: seldon at /x/seldon (HEAD aaa -> bbb); the run measured no one kit"
#: The fixture's record command: a fail whose names are the JSON in `SEL325_FAILING` (absent: the line has no field).
RECORD = '''import json, os, subprocess, sys
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
failing = json.loads(os.environ.get("SEL325_FAILING", "null"))
payload = {"commit": head, "passed": bool(os.environ.get("SEL325_PASS"))}
if failing is not None:
    payload["failing"] = failing
os.makedirs("kit", exist_ok=True)
with open("kit/passes.jsonl", "a") as fh:
    fh.write(json.dumps({"payload": payload}) + "\\n")
sys.exit(int(os.environ.get("SEL325_EXIT", "0" if payload["passed"] else "1")))
'''


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("SEL325_FAILING", "SEL325_PASS", "SEL325_EXIT"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def repo(tmp_path) -> Path:
    r = S266.make_repo(tmp_path)
    (r / "tools/record.py").write_text(RECORD, encoding="utf-8")
    S266.git(r, "commit", "-qam", "the record command")
    return r


def cfg(repo: Path, tmp_path: Path, field: str | None = FIELD, **over) -> dict:
    more = {**({"failed_field": field} if field else {}), **over}
    return {**S266.cfg(repo, tmp_path), GRec.CONFIG_KEY: S266.decl("scheduled", **more)}


def gate_run(repo: Path) -> dict:
    return [e["payload"] for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN][-1]


def scheduled(repo, tmp_path, monkeypatch, failing, **kw) -> dict:
    if failing is not None:
        monkeypatch.setenv("SEL325_FAILING", json.dumps(failing))
    out = GATE.run_scheduled(repo, cfg(repo, tmp_path, **kw), "due: red")
    got = gate_run(repo)
    assert got["outcome"] == "fail" and out["failed_files"] == got["failed_files"], out
    return got


def merge(repo, tmp_path, **kw) -> tuple:
    S266.branch(repo, {"newtop/x.txt": "x\n"})
    out = W._gate(repo, cfg(repo, tmp_path, **kw), repo, "task", call_site="merge_gate", base="main", task_id="t1",
                  branch="task", full=True)
    return out, gate_run(repo)


# ===================================================================================== the declaration

def test_the_key_is_optional_and_a_name_when_given():
    assert S266.decl()["failed_field"] is None
    d = S266.decl(failed_field=FIELD)
    assert d["failed_field"] == FIELD and GRec.parse(d) == d and GRec.parse(S266.decl()) == S266.decl()
    for bad in ("", " ", 3, ["payload.failing"]):
        with pytest.raises(GRec.GateRecordError, match="failed_field"):
            S266.decl(failed_field=bad)


# ===================================================================================== the scheduled run

def test_a_red_scheduled_run_names_the_file_and_a_merge_gate_runs_it(repo, tmp_path, monkeypatch):
    got = scheduled(repo, tmp_path, monkeypatch, [SQUIDDY])
    assert got["failed_files"] == ["tests/test_s.py"]
    assert got["failed_reading"] == {"field": FIELD, "reason": None, "unresolved": []}
    assert got["per_test"]["status"] == "unavailable"
    # R39: a merge gate that meets this red main runs the named file, and owes nothing for it.
    S266.branch(repo, {"tests/test_other.py": "def test_o():\n    pass\n"})
    c = cfg(repo, tmp_path)
    plan = GP.plan(repo, c["gate"], base="main", gate_command=None, events=read_events(repo), branch="task",
                   closure=GP.main_red(read_events(repo)))
    assert plan["main_red"]["applied"] == "failed_files"
    assert plan["always"]["main_red"] == ["tests/test_s.py"] and "tests/test_s.py" in plan["tests"]


def test_a_covered_main_whose_newest_line_is_a_fail_names_that_lines_files(repo, tmp_path, monkeypatch):
    judged = S266.git(repo, "rev-parse", "HEAD")
    (repo / S266.LEDGER).write_text(json.dumps(
        {"payload": {"commit": judged, "passed": False, "failing": [SQUIDDY]}}) + "\n", encoding="utf-8")
    S266.git(repo, "commit", "-qam", "a fail line")
    c = cfg(repo, tmp_path)
    c[GRec.CONFIG_KEY]["command"] = "true"
    GATE.run_scheduled(repo, c, "due: covered")
    got = gate_run(repo)
    assert got["outcome"] == "fail" and got["gate_record"]["coverage"]["recorded"] == judged
    assert got["failed_files"] == ["tests/test_s.py"]


def test_a_run_that_could_not_judge_names_nothing_even_when_it_wrote_a_line(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("SEL325_EXIT", "4")
    got = scheduled(repo, tmp_path, monkeypatch, [SQUIDDY], unrunnable_exits=[4])
    assert got["failed_files"] == [] and "gate_unrunnable" in got["failed_reading"]["reason"]


def test_a_pass_carries_no_reading(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("SEL325_PASS", "1")
    GATE.run_scheduled(repo, cfg(repo, tmp_path), "due: green")
    got = gate_run(repo)
    assert got["outcome"] == "pass" and got["failed_files"] == [] and "failed_reading" not in got


# ===================================================================================== what the line says

@pytest.mark.parametrize("failing,field,words", [
    ([SQUIDDY], None, "declares no failed_field"),
    (None, FIELD, "holds no payload.failing"),
    ("FAILED tests/test_s.py::test_s", FIELD, "not a list"),
    ([], FIELD, "names no failed test"),
])
def test_a_line_that_gives_no_name_is_as_before_and_says_so(repo, tmp_path, monkeypatch, failing, field, words):
    got = scheduled(repo, tmp_path, monkeypatch, failing, field=field)
    assert got["failed_files"] == [] and words in got["failed_reading"]["reason"], got["failed_reading"]


def test_an_entry_that_is_no_file_is_kept_by_name_and_is_not_a_failed_file(repo, tmp_path, monkeypatch):
    gone = "FAILED tests/test_gone.py::test_x"
    got = scheduled(repo, tmp_path, monkeypatch, [ENVIRONMENT, SQUIDDY, gone, 7])
    assert got["failed_files"] == ["tests/test_s.py"]
    assert got["failed_reading"]["unresolved"] == [ENVIRONMENT, gone, "7"]


def test_a_red_main_whose_names_are_no_files_is_still_answered_with_the_bounded_set(repo, tmp_path, monkeypatch):
    got = scheduled(repo, tmp_path, monkeypatch, [ENVIRONMENT])
    assert got["failed_files"] == [] and "is a test file" in got["failed_reading"]["reason"]
    S266.branch(repo, {"src/s.txt": "s2\n"})
    plan = GP.plan(repo, cfg(repo, tmp_path)["gate"], base="main", gate_command=None, events=read_events(repo),
                   branch="task", closure=GP.main_red(read_events(repo)))
    assert plan["main_red"]["applied"] == "bounded"


@pytest.mark.parametrize("entry,file", [
    ("tests/test_s.py", "tests/test_s.py"),
    ("tests/test_s.py::test_s", "tests/test_s.py"),
    ("./tests/test_s.py", "tests/test_s.py"),
    ("FAILED tests/test_s.py::test_s[a - b] - assert 1 == 2", "tests/test_s.py"),
    ("ERROR tests/test_s.py - ImportError: no std::x", "tests/test_s.py"),
    ("ERROR ../squiddy/tests/test_s.py::test_s", "tests/test_s.py"),
    ("/clone/run0/tests/test_s.py", "tests/test_s.py"),
    ("docs/guide.md", None),            # a file, and no test file: never handed to pytest
    ("tests", None), ("", None), ("::x", None), ("../..", None),
])
def test_an_entry_resolves_to_a_test_file_of_the_tree_as_written_or_by_its_tail(repo, entry, file):
    assert GRec.resolve_failed(repo, entry) == file


def test_the_longest_tail_wins(repo):
    (repo / "sub/tests").mkdir(parents=True)
    (repo / "sub/tests/test_s.py").write_text("", encoding="utf-8")
    assert GRec.resolve_failed(repo, "../p/sub/tests/test_s.py::t") == "sub/tests/test_s.py"


# ===================================================================================== the merge round's record

@pytest.mark.parametrize("branch_line", ["commit", "discard"])
def test_the_merge_rounds_record_names_the_files(repo, tmp_path, monkeypatch, branch_line):
    monkeypatch.setenv("SEL325_FAILING", json.dumps([SQUIDDY, ENVIRONMENT]))
    out, got = merge(repo, tmp_path, branch_line=branch_line)
    assert not out["ok"] and got["outcome"] == "fail" and got["tier"] == "full"
    assert out["failed_files"] == got["failed_files"] == ["tests/test_s.py"]
    assert got["failed_reading"]["unresolved"] == [ENVIRONMENT]


def test_an_undeclared_merge_record_is_as_before_and_says_so(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("SEL325_FAILING", json.dumps([SQUIDDY]))
    out, got = merge(repo, tmp_path, field=None)
    assert out["failed_files"] == got["failed_files"] == []
    assert "declares no failed_field" in got["failed_reading"]["reason"]
