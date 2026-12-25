"""SEL-274 (REVIEW-016 F-13 to F-23): a gate counts only what ran, and a record accepts only what was read.

Each reader below took a missing or unreadable measurement for a clean one
(`docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml`):

- Part A, selection and the budget: a `#` or blank line inside a string is code (F-13); a table another recorder made
  is stale and is re-recorded (F-14); a unit the recorder did not see makes no table (F-15); a gate that timed out or
  ran no test ran no file (F-16); a change whose later gate ran the file is not charged for it (F-17); a test that
  reads source is recorded as its reader (F-18).
- Part B, the tool gate, the records and a clean install: a tool the network gate does not know is refused (F-19); a
  quoted branch is not a landing (F-20); the printed read-none template is not a receipt (F-21); coverage.py is
  declared and its version checked (F-22); one helper builds a Click runner on any Click (F-23).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import click
import pytest
import yaml

from seldon.commands import cc
from seldon.commands import dispatch_gate as GATE
from seldon.commands import prior_art as pa_cmd
from seldon.core import controls as C
from seldon.core import filing as F
from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core import prior_art as pa
from seldon.core import sessions_port as SP
from tests import test_replay_says_what_it_lands as LANDS
from tests import test_sel171_a_code_change_plans_the_tests_that_reach_it as S171
from tests import test_sel174_the_merge_gate_runs_a_budgeted_share as S174
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175
from tests import test_sel208_the_scheduled_run_comes_due_by_the_tables_age as S208
from tests import test_sel231_receipts_saved as S231
from tests.test_num001r_task_numbers_allocated import repo as graph_repo  # noqa: F401  (fixture)
from tests.test_prior_art import _note, proj  # noqa: F401  (proj is a fixture)
from tests.test_sel171_a_code_change_plans_the_tests_that_reach_it import repo  # noqa: F401  (fixture)
from tests.test_sel231_receipts_saved import graphs  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[1]
SEL081 = "tests/test_sel081_store_lock_and_reconcile.py"


def _plain_units(monkeypatch) -> None:
    """The units are real pytest processes: the outer run's plugin options and xdist names must not reach them."""
    for k in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER", "PYTEST_XDIST_TESTRUNUID", "PYTEST_CURRENT_TEST"):
        monkeypatch.delenv(k, raising=False)


# ================================================================================================ F-13: a string's lines

TEXTY = '''"""A module that prints a role text."""


def role():
    return """intro

# Heading
body
"""


def other():
    return f"""{1}

# Formatted
"""
'''


def _texty(r: Path) -> None:
    """`pkg/mod.py` becomes TEXTY on main, recorded by a table in which test_alpha ran `role` and test_beta `other`."""
    S171.git(r, "checkout", "-q", "main")
    S171.write(r, {"pkg/mod.py": TEXTY})
    sha = S171.commit(r, "texty", S171.T0 + 70)
    units = {**S171.UNITS,
             "tests/test_alpha.py": {"reach": {"pkg/mod.py": ["<module>", "role"]}, "seconds": 5.0},
             "tests/test_beta.py": {"reach": {"pkg/mod.py": ["<module>", "other"]}, "seconds": 5.0}}
    GR.write_table(r / S171.TABLE, commit=sha, recorder=GR.recorder_version(), copies=S171.COPIES,
                   code_roots=["pkg", "tests"], test_roots=["tests"], units=units, source="texty")
    S171.commit(r, "table", S171.T0 + 80)
    _rebase(r)


def _rebase(r: Path) -> None:
    S171.git(r, "checkout", "-q", "feat")
    S171.git(r, "-c", "core.hooksPath=/dev/null", "rebase", "-q", "main")


@pytest.mark.parametrize("old, new, want", [
    ("# Heading\n", "# Other heading\n", "tests/test_alpha.py"),
    ("intro\n\n#", "intro\n\n\n#", "tests/test_alpha.py"),
    ("# Formatted\n", "# Reformatted\n", "tests/test_beta.py"),
    ("{1}\n\n#", "{1}\n\n\n#", "tests/test_beta.py"),
], ids=["hash_line", "blank_line", "hash_line_in_an_f_string", "blank_line_in_an_f_string"])
def test_a_changed_line_inside_a_string_is_code(repo, old, new, want):  # noqa: F811
    _texty(repo)
    S171.edit(repo, "pkg/mod.py", old, new)
    S171.commit(repo, "text", S171.T0 + 120)
    p = S171.plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == [want]
    assert p["reach"]["paths"]["pkg/mod.py"]["skipped"] == 0


def test_a_real_comment_and_a_real_blank_line_still_select_nothing(repo):  # noqa: F811
    _texty(repo)
    S171.edit(repo, "pkg/mod.py", "def role():\n", "def role():\n    # why\n\n")
    S171.commit(repo, "comment", S171.T0 + 120)
    p = S171.plan(repo)
    assert p["tests"] == [] and p["reach"]["paths"]["pkg/mod.py"]["skipped"] == 2


# ================================================================================================ F-14: the recorder

def _other_recorder(r: Path, rel: str, row_format: str = "0") -> None:
    """SEL-297, Amendment 54.2 of AD-034-R32: "Only another row format voids a row"; another recorder alone does not."""
    t = GR.read_table(r / rel)
    GR.write_table(r / rel, commit=t.commit, recorder="another00000", copies=t.copies, code_roots=t.code_roots,
                   test_roots=t.test_roots, units=t.units, source="another recorder", row_format=row_format)


def test_a_table_of_another_row_format_is_owed_and_of_another_recorder_alone_is_not(repo):  # noqa: F811
    S171.git(repo, "checkout", "-q", "main")
    _other_recorder(repo, S171.TABLE)
    S171.commit(repo, "the older recorder's table", S171.T0 + 70)
    _rebase(repo)
    S171.edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    S171.commit(repo, "alpha", S171.T0 + 120)
    p = S171.plan(repo)
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"][0].startswith("coverage_map_stale: ") and "another00000" in p["owed"][0]
    assert f"makes format {GR.ROW_FORMAT}" in p["owed"][0]
    _other_recorder(repo, S171.TABLE, GR.ROW_FORMAT)
    cmap = S171.gcfg()["coverage_map"]
    assert GR.load(repo, cmap, S171.git(repo, "merge-base", "HEAD", "main"))[1] == []


def test_status_says_why_a_table_of_another_row_format_cannot_be_trusted(tmp_path):
    young = S208.make_repo(tmp_path, age_s=60)
    gcfg = S208._gcfg(young)
    assert GP.reach_age(young, gcfg, "main")["untrusted"] is None
    _other_recorder(young, S208.TABLE)
    S208._git(young, "commit", "-qam", "the older recorder's table")
    assert "another00000" in GP.reach_age(young, gcfg, "main")["untrusted"]


def test_the_scheduled_run_re_records_a_table_of_another_row_format_on_the_same_tree(tmp_path, monkeypatch):
    # Without this the run comes due, finds the tree unchanged, answers `current`, and the table stays stale.
    _plain_units(monkeypatch)
    r = S175.make_repo(tmp_path)
    cfg = S175._cfg(r, "true")
    assert GATE.run_scheduled(r, cfg, "due: first")["reach"]["outcome"] == GATE.REACH_RECORDED
    _other_recorder(r, S175.TABLE)
    S175.git(r, "commit", "-qam", "the older recorder's table")
    again = GATE.run_scheduled(r, cfg, "due: another recorder")
    assert again["reach"]["outcome"] == GATE.REACH_RECORDED, again["reach"]
    assert GR.read_table(r / S175.TABLE).recorder == GR.recorder_version()


# ================================================================================================ F-15: an unseen unit

UNSEEN, SEEN = "tests/test_a.py", "tests/test_b.py"


def _checkpoint(tmp_path: Path, **over) -> Path:
    """Two units' rows: test_a's with `over`, and test_b's good one (SEL-289: a table needs one)."""
    row = {"unit": "tests/test_a.py", "exit": 0, "error": None, "hook_errors": 0, "no_coverage": [], "seconds": 1.0,
           "reach": {"pkg/core.py": ["used"]}, "reads": [], "lists": [], "reads_log": True, "n_proc": 1,
           "commit": "c1", "recorder": GR.recorder_version(), "key": "k1"}
    p = tmp_path / GR.CHECKPOINT
    p.write_text("".join(json.dumps(r) + "\n" for r in ({**row, **over}, {**row, "unit": SEEN, "key": "k2"})),
                 encoding="utf-8")
    return p


def _table(tmp_path: Path, ckpt: Path) -> GR.Table:
    return GR.table_from_checkpoint(ckpt, tmp_path / "t.json.gz", units=[UNSEEN, SEEN], commit="c1",
                                    rcfg=S175.rcfg(), copies={}, source="test")


@pytest.mark.parametrize("over, word", [
    ({"reads_log": False}, "reads log"),
    ({"n_proc": 0, "reach": {}}, "no process"),
    ({"reach": {"<unreadable>": ["DataError"], "pkg/core.py": ["used"]}}, "unreadable"),
], ids=["no_reads_log", "no_process", "unreadable_data"])
def test_a_unit_the_recorder_did_not_see_is_left_out_of_the_table_and_is_named(tmp_path, over, word):
    assert GR.needs_retry({"exit": 0, "error": None, "reads_log": True, "n_proc": 1, "reach": {}, **over})
    t = _table(tmp_path, _checkpoint(tmp_path, **over))
    assert list(t.refused_rows) == [UNSEEN] and word in t.refused_rows[UNSEEN]
    assert list(t.units) == [SEEN]


def test_a_unit_seen_whole_is_in_the_table(tmp_path):
    t = _table(tmp_path, _checkpoint(tmp_path))
    assert t.by_func[("pkg/core.py", "used")] == {UNSEEN, SEEN} and t.refused_rows == {}


def test_a_unit_whose_command_hides_the_recorder_is_retried_and_blocks_the_table(tmp_path, monkeypatch):
    _plain_units(monkeypatch)
    r = S175.make_repo(tmp_path)
    # `env -u`: the unit's own command drops what would start the hook, so its row is empty and its tests pass.
    cfg = S175.rcfg(unit_command="env -u PYTHONPATH -u COVERAGE_PROCESS_START " + S175.RECORD["unit_command"])
    out = tmp_path / "out"
    got = GR.record(r, out, cfg, {}, primary=None, env_primary=r, only=["tests/test_c.py"], say=lambda s: None)
    assert [(x["exit"], x["attempt"]) for x in S175.rows(out)] == [(0, 1), (0, 2)] and got["failures"] == 2
    assert got["failing_tests"] == [], "its tests passed: it is unmeasured, not failing"
    with pytest.raises(GR.RecordError, match="tests/test_c.py"):
        GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                 commit=got["commit"], rcfg=cfg, copies={}, source="test")


# ================================================================================================ F-16: what a gate ran

@pytest.mark.parametrize("over", [{"outcome": "timeout", "tests_run": None}, {"outcome": "timeout", "tests_run": 40},
                                  {"outcome": "fail", "tests_run": None}, {"outcome": "fail", "tests_run": 0},
                                  {"outcome": "pass", "tests_run": None}])
@pytest.mark.parametrize("tier", ["full", "scoped"])
def test_a_gate_that_timed_out_or_ran_no_test_ran_no_file(tier, over):
    e = S174.run_event(hours_before=1, tier=tier, tests=["tests/test_a.py"] if tier == "scoped" else [], **over)
    h = GB.history([e])
    assert h["full"] is None and h["ran"] == {}


def test_a_gate_that_ran_its_tests_counts_red_or_green():
    full = S174.run_event(hours_before=2, outcome="fail", failed=["tests/test_b.py"], tests_run=9)
    scoped = S174.run_event(hours_before=1, tier="scoped", tests=["tests/test_a.py"], tests_run=3)
    h = GB.history([full, scoped])
    assert h["full"] is not None and set(h["ran"]) == {"tests/test_a.py"} and set(h["failed"]) == {"tests/test_b.py"}


def test_a_passing_record_command_ran_the_suite_though_it_counts_no_tests():
    """Where the full tier is `gate_record` (squiddy), every `gate_run` has `tests_run: null`: its reading is the
    ledger's line, whose pass means every run passed. A pass is evidence the files ran; a fail or a timeout is not."""
    steps = [{"kind": "gate_record", "command": "record", "ran": True}]
    assert GB.history([S174.run_event(hours_before=1, tests_run=None, steps=steps)])["full"] is not None
    for outcome in ("fail", "timeout"):
        e = S174.run_event(hours_before=1, tests_run=None, steps=steps, outcome=outcome)
        assert GB.history([e])["full"] is None, outcome


# ================================================================================================ F-17: the charge

def _escaped(later: list) -> list:
    x = S174._budgeted(10, "x", ["tests/test_c.py"])
    red = S174.run_event(hours_before=1, call_site="scheduled", failed=["tests/test_c.py"])
    return [g["branch"] for g in GB.escapes([x, *later, S174._landed(5, "x"), red], red)]


def test_a_change_whose_later_gate_ran_the_file_is_not_charged():
    run = S174.run_event
    assert _escaped([]) == ["x"]
    assert _escaped([run(hours_before=8, branch="x", call_site="regate", tests_run=9)]) == []
    assert _escaped([run(hours_before=8, branch="x", tier="scoped", tests=["tests/test_c.py"], tests_run=2)]) == []


def test_a_later_gate_that_is_no_evidence_leaves_the_charge():
    run = S174.run_event
    assert _escaped([run(hours_before=8, branch="other", tests_run=9)]) == ["x"], "another branch's gate"
    assert _escaped([run(hours_before=8, branch="x", outcome="timeout", tests_run=None)]) == ["x"], "it timed out"
    assert _escaped([run(hours_before=8, branch="x", tier="scoped", tests=["tests/test_a.py"], tests_run=2)]) == ["x"]
    # A gate after the landing is not what the change merged on.
    x = S174._budgeted(10, "x", ["tests/test_c.py"])
    red = run(hours_before=1, call_site="scheduled", failed=["tests/test_c.py"])
    after = run(hours_before=3, branch="x", tests_run=9)
    assert len(GB.escapes([x, S174._landed(5, "x"), after, red], red)) == 1


# ================================================================================================ F-18: source readers

READER_TESTS = {
    "tests/test_text.py": "from pathlib import Path\n\n\ndef test_t():\n"
                          "    assert 'CONST' in Path('pkg/core.py').read_text()\n",
    "tests/test_getsource.py": "from inspect import getsource\nfrom pkg import core\n\n\ndef test_g():\n"
                               "    assert 'return 3' in getsource(core.unused)\n",
    "tests/test_tree.py": "from pathlib import Path\n\n\ndef test_r():\n"
                          "    assert [p.read_text() for p in sorted(Path('pkg').rglob('*.py'))]\n",
    "tests/test_child_reads.py": "import subprocess, sys\n\n\ndef test_c():\n    code = \"open('pkg/core.py').read()\"\n"
                                 "    subprocess.run([sys.executable, '-c', code], check=True)\n",
    # Imports the module, runs a child that does, prints a traceback through it and copies it: none reads it as text.
    "tests/test_only_imports.py": "import shutil, subprocess, sys, traceback\nimport pkg.child\n"
                                  "from pkg.core import used\n\n\ndef test_i(tmp_path):\n    try:\n        used(1)\n"
                                  "    except TypeError:\n        assert traceback.format_exc()\n"
                                  "    subprocess.run([sys.executable, 'pkg/child.py'], check=False)\n"
                                  "    shutil.copytree('pkg', tmp_path / 'pkg')\n",
}
READERS = {"tests/test_text.py", "tests/test_getsource.py", "tests/test_tree.py", "tests/test_child_reads.py"}


@pytest.fixture
def recorded(tmp_path, monkeypatch):
    """The scaffold project with tests that read source in four ways and one that does not, really recorded."""
    _plain_units(monkeypatch)
    r = S175.make_repo(tmp_path)
    for rel, text in READER_TESTS.items():
        (r / rel).write_text(text, encoding="utf-8")
    S175.git(r, "add", "-A")
    S175.git(r, "commit", "-qm", "readers")
    out = tmp_path / "out"
    got = GR.record(r, out, S175.rcfg(workers=4), {}, primary=None, env_primary=r, only=sorted(READER_TESTS),
                    say=lambda s: None)
    assert got["failures"] == 0 and got["failing_tests"] == [], S175.rows(out)
    table = GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                     commit=got["commit"], rcfg=S175.rcfg(), copies={}, source="test")
    return r, table


def _select(r: Path, table: GR.Table, path: str) -> dict:
    return GR.select_code(r, "HEAD", path, table, {"source_readers": {}}, {})


def test_the_recorder_sees_a_test_that_reads_source_and_not_one_that_imports_it(recorded):
    r, table = recorded
    assert table.reads.get("pkg/core.py") == READERS
    # No test executed `unused`: only the tests that read its text are selected by a change to it.
    core = r / "pkg" / "core.py"
    core.write_text(core.read_text().replace("return 3", "return 33"))
    got = _select(r, table, "pkg/core.py")
    assert got["tests"] == READERS and "source_read" in got["by"]


def test_a_new_module_selects_the_tests_that_list_its_directory(recorded):
    r, table = recorded
    (r / "pkg" / "fresh.py").write_text("import os\n", encoding="utf-8")
    S175.git(r, "add", "-A")
    got = _select(r, table, "pkg/fresh.py")
    assert got["tests"] == {"tests/test_tree.py"} and "source_listing" in got["by"]


def test_an_unused_import_in_an_arbitrary_module_selects_the_pyflakes_test(tmp_path, monkeypatch):
    """The real test file, really recorded: `tests/test_sel081_...` reads every module of `seldon/` through `rglob` and
    `read_text`, and nothing in `source_readers` names it. Only its pyflakes test is run, to keep the recording short."""
    _plain_units(monkeypatch)
    tree = tmp_path / "seldon_clone"
    subprocess.run(["git", "clone", "-q", "--shared", str(ROOT), str(tree)], check=True)
    cfg = S175.rcfg(code_roots=["scripts", "seldon", "tests"], copy_roots=["seldon"], unit_timeout_s=600,
                    unit_command=S175.RECORD["unit_command"] + " -k no_pyflakes_message")
    out = tmp_path / "out"
    got = GR.record(tree, out, cfg, {}, primary=None, env_primary=ROOT, only=[SEL081], say=lambda s: None)
    table = GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                     commit=got["commit"], rcfg=cfg, copies={}, source="test")
    path, line = "seldon/core/gate_budget.py", "def _order(files: list, seed_text: str) -> list:\n"
    f = tree / path
    text = f.read_text(encoding="utf-8")
    assert line in text
    f.write_text(text.replace(line, line + "    import os\n", 1), encoding="utf-8")
    assert SEL081 in _select(tree, table, path)["tests"]


# ================================================================================================ F-19: the tool gate

def _refusal(tool: str, allow=(), **tool_input):
    return C.network_refusal({"tool_name": tool, "tool_input": tool_input}, list(allow))


def test_the_resource_directory_tool_is_an_mcp_call_and_has_a_control_plant():
    assert _refusal("ReadMcpResourceDirTool", server="x", uri="x://d")["server"] == "x"
    assert _refusal("ReadMcpResourceDirTool", ["x"], server="x", uri="x://d") is None
    assert _refusal("ReadMcpResourceDirTool", ["x"], server="y", uri="y://d")["server"] == "y"
    assert "ReadMcpResourceDirTool" in {tool for _s, _a, tool, _i, admit in C._NETWORK_PLANTS if not admit}


@pytest.mark.parametrize("allow", [[], ["docs.planted.example"]], ids=["none", "allowlist"])
@pytest.mark.parametrize("tool", ["RemoteTrigger", "SendMessage", "PushNotification", "SavePlugin", "DesignSync",
                                  "ListAgents", "McpTaskCheck", "Artifact", "AToolOfTheNextRelease", ""])
def test_a_tool_the_gate_does_not_know_is_refused_under_a_held_header(tool, allow):
    got = _refusal(tool, allow)
    assert got is not None and "does not know" in got["reason"]


@pytest.mark.parametrize("tool", ["Bash", "Read", "Edit", "MultiEdit", "Write", "NotebookEdit", "Glob", "Grep", "Agent",
                                  "Task", "Skill", "ToolSearch", "Monitor", "TaskStop", "Workflow", "TodoWrite"])
def test_a_local_tool_goes_through(tool):
    assert _refusal(tool) is None and _refusal(tool, ["docs.planted.example"]) is None


def test_the_controls_plant_an_unknown_tool_and_a_local_one():
    plants = {(tool, admit) for _s, _a, tool, _i, admit in C._NETWORK_PLANTS}
    assert (C.PLANT_UNKNOWN_TOOL, False) in plants
    assert ("Bash", True) in plants


# ================================================================================================ F-20: a quoted branch

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("body", ["Diagnose why `{b}` was kept. Read it; do not land it.",
                                  "Land the kept branch `{b}`."], ids=["quotes", "says_land"])
def test_naming_a_kept_branch_without_a_lands_header_writes_no_edge_and_says_how_to_declare_one(
        graph_repo, neo4j_driver, body):  # noqa: F811
    root = LANDS._blocked_with_kept_branch(graph_repo, neo4j_driver)
    task = graph_repo / "cc_tasks" / "2026-12-02_SEL-090_diag.md"
    task.write_text(LANDS._text("SEL-090", body=body.format(b=LANDS.BRANCH)), encoding="utf-8")
    said: list = []
    got = cc.register_task_file(
        project_dir=graph_repo, config=yaml.safe_load((graph_repo / "seldon.yaml").read_text(encoding="utf-8")),
        driver=neo4j_driver, database=LANDS.TEST_DATABASE, domain_config=LANDS.DOMAIN, session_id=None,
        task_path=task, allow_untracked=True, emit=said.append)
    assert LANDS._edges(neo4j_driver) == [] and got["lands"] == []
    assert F.landing_tasks(neo4j_driver, LANDS.TEST_DATABASE) == set()
    assert [x for x in said if f"**{F.LANDS_HEADER}:** {root['artifact_id'][:8]}" in x], said


# ================================================================================================ F-21: the template

def _template(out: dict) -> str:
    (line,) = [x for x in pa_cmd.saved_lines(out) if pa.READ_NONE_KIND in x]
    return line[line.index("- " + pa.READ_NONE_KIND):]


def _verify_line(g, line: str):
    note = _note(g, "AD-099_x.md", S231._body([line], [S231._search(g, "internal")["saved"]["line"]],
                                              extra_external="No prior art states the principle.\n\n"))
    return pa.verify_note(note, S231._s(g), library=S231.StubLibrary(rows=S231.ROWS))


def test_the_printed_read_none_line_pasted_unedited_fails(graphs):  # noqa: F811
    line = _template(S231._search(graphs, "graphs"))
    assert not re.search(r"rows all \d", line), "the row count is the reader's to write"
    assert _verify_line(graphs, line).verdict == "fail"
    counted = re.sub(r"rows .*$", f"rows all {len(S231.ROWS)}", line)
    v = _verify_line(graphs, counted)
    assert v.verdict == "fail", "the count alone names no reader"
    assert any(r.status == pa.MALFORMED and "reader" in r.detail for r in v.receipts)
    assert _verify_line(graphs, re.sub(r"reader <[^>]*>", "reader cc:c0", counted)).verdict == "pass"


@pytest.mark.parametrize("reader", ["<me>", "me>", "<me"])
def test_a_reader_holding_an_angle_bracket_is_refused(graphs, reader):  # noqa: F811
    ref = S231._search(graphs, "graphs")["saved"]["id"]
    line = f"- read-none receipt: saved {ref} | reader {reader} | rows all {len(S231.ROWS)}"
    assert _verify_line(graphs, line).verdict == "fail"


# ================================================================================================ F-22: coverage.py

def test_the_dev_extras_declare_coverage_at_the_version_the_recorder_needs():
    dev = (ROOT / "pyproject.toml").read_text(encoding="utf-8").split("\ndev = [", 1)[1].split("\n]", 1)[0]
    assert GR.COVERAGE_MIN == (7, 10)
    assert '"coverage>=' + ".".join(str(n) for n in GR.COVERAGE_MIN) + '"' in dev


@pytest.mark.parametrize("version, ok", [("7.9.2", False), ("6.5", False), ("7.10", True), ("7.10.0b1", True),
                                         ("7.13.4", True), ("8.0", True), ("unknown", False)])
def test_the_probe_reads_the_version_of_the_units_coverage(tmp_path, version, ok):
    # A stand-in `coverage` first on the unit's path, as an older install would be.
    fake = tmp_path / "tree"
    (fake / "coverage").mkdir(parents=True)
    (fake / "coverage" / "__init__.py").write_text(f"__version__ = {version!r}\n", encoding="utf-8")
    if ok:
        GR.coverage_probe(fake, sys.executable, 60)
        return
    with pytest.raises(GR.RecordError, match=GR.NO_COVERAGE) as exc:
        GR.coverage_probe(fake, sys.executable, 60)
    assert version in str(exc.value) and "7.10" in str(exc.value)


# ================================================================================================ F-23: Click

def test_the_runner_is_built_for_a_click_with_and_without_mix_stderr():
    class Old:
        def __init__(self, charset="utf-8", mix_stderr=True):
            self.mix_stderr = mix_stderr

    class New:
        def __init__(self, charset="utf-8"):
            self.charset = charset

    assert SP.split_runner(Old).mix_stderr is False
    assert isinstance(SP.split_runner(New), New)


def test_the_split_runner_keeps_stderr_off_stdout():
    @click.command()
    def both():
        click.echo("out")
        click.echo("err", err=True)
    r = SP.split_runner().invoke(both)
    assert (r.stdout, r.stderr) == ("out\n", "err\n")


def test_nothing_passes_mix_stderr_but_the_helper():
    found = [str(p.relative_to(ROOT)) for d in ("seldon", "tests") for p in (ROOT / d).rglob("*.py")
             if re.search(r"CliRunner\(\s*mix_stderr", p.read_text(encoding="utf-8"))]
    assert found == []
