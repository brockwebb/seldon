"""SEL-066 Part B: the reconciler's reason, the reference class, the dashboard.

`cc_tasks/2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_
are_answered.md`, answering factory's filings (each `cc_tasks/<date>_filing_from_factory_...md`):

- `47a3f64a`: the observability dashboard counts each Claude Code turn once per content block;
- `b4951088` item 2: hazbrief HB-230's rendered `REGISTER.md` was named by c7 with no reason. Read from hazbrief's
  history, it was written after the pass's reconcile had run (the next pass committed it, `1f1a20c7`); c7 now says so.
  Item 1 (a reconciler class for an uncommitted Desktop write) is ruled in AD-038 ADDENDUM 19 and not built here;
- `9ba1d312`: registration prints the task's reference class from the command the project declares.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch as CMD
from seldon.core import reference_class as RC

ROOT = Path(__file__).resolve().parents[1]


def _collector():
    spec = importlib.util.spec_from_file_location("observability_collect_sel066",
                                                  ROOT / "scripts" / "observability_collect.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================ 47a3f64a: one count per message

def _block(msg_id, kind, usage, ts="2026-11-28T10:00:00Z", **extra):
    return json.dumps({"type": "assistant", "timestamp": ts, **extra,
                       "message": {"id": msg_id, "content": [{"type": kind}], "usage": usage}})


USAGE = {"input_tokens": 10, "output_tokens": 200, "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 50000}


def test_a_two_block_message_whose_usage_is_repeated_is_counted_once():
    """factory's test: Claude Code writes one line per content block and repeats the message's usage on each."""
    oc = _collector()
    lines = [_block("msg_1", "thinking", USAGE), _block("msg_1", "tool_use", USAGE),
             json.dumps({"type": "user", "message": {"content": "tool result"}}),
             _block("msg_2", "text", {"input_tokens": 1, "output_tokens": 2})]
    tok = oc.transcript_tokens(lines)
    assert tok == {"input": 11, "output": 202, "cache_creation": 3000, "cache_read": 50000}


def test_a_line_with_no_message_id_falls_back_to_request_id_then_uuid_then_counts_alone():
    oc = _collector()
    u = {"input_tokens": 1}
    nid = [json.dumps({"type": "assistant", "requestId": "req_1", "message": {"usage": u}}),
           json.dumps({"type": "assistant", "requestId": "req_1", "message": {"usage": u}}),
           json.dumps({"type": "assistant", "uuid": "u-1", "message": {"usage": u}}),
           json.dumps({"type": "assistant", "message": {"usage": u}}),
           json.dumps({"type": "assistant", "message": {"usage": u}})]
    assert oc.transcript_tokens(nid)["input"] == 4, "req_1 once, u-1 once, and two lines with no key each once"


def test_the_week_window_still_drops_old_lines():
    oc = _collector()
    since = datetime(2026, 11, 21, tzinfo=timezone.utc)
    lines = [_block("old", "text", USAGE, ts="2026-11-01T00:00:00Z"), _block("new", "text", USAGE)]
    assert oc.transcript_tokens(lines, since)["output"] == 200


def test_collect_tokens_stores_the_once_per_message_figure(tmp_path, monkeypatch):
    """End to end through `collect_tokens` and `metrics.db`'s schema."""
    oc = _collector()
    root = tmp_path / "projects"
    proj = root / "-x-proj"
    proj.mkdir(parents=True)
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    (proj / "s.jsonl").write_text("\n".join(_block("m", k, USAGE, ts=now) for k in ("thinking", "text", "tool_use"))
                                  + "\n")
    monkeypatch.setattr(oc, "CLAUDE_PROJECTS_ROOT", root)
    conn = oc.init_db(tmp_path / "metrics.db")
    oc.collect_tokens(conn, now, [{"project_dir": Path("/x/proj"), "slug": "proj"}])
    conn.commit()
    got = dict(conn.execute("SELECT metric_name, metric_value FROM metrics WHERE scope = 'proj'").fetchall())
    assert got["tokens.output.weekly"] == 200, "three block lines of one message: 200, not 600"


# ============================================================================ b4951088 item 2: c7 names why

def _repo(tmp_path):
    p = tmp_path / "r"
    (p / "docs" / "decisions" / "register").mkdir(parents=True)
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *args], cwd=p, check=True)
    (p / "README.md").write_text("r\n")
    subprocess.run(["git", "add", "-A"], cwd=p, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=p, check=True)
    return p


def test_a_governed_path_written_after_the_reconcile_is_named_with_that_reason(tmp_path, monkeypatch):
    """HB-230's shape: the pass reconciled (nothing left), then `seldon decision` rendered REGISTER.md before c7 read
    the tree. c7's list named the path with no reason; it now says the next pass commits it."""
    p = _repo(tmp_path)
    monkeypatch.setattr(CMD, "_registered_files", lambda driver, database: set())
    done = {"commits": [], "unreconciled": [{"path": "src/x.py", "why": "not machine-written governed state"}]}
    (p / "docs" / "decisions" / "REGISTER.md").write_text("# register\n")
    (p / "src").mkdir()
    (p / "src" / "x.py").write_text("x\n")
    out = CMD._unreconciled(p, {}, None, "db", done)
    assert {"path": "src/x.py", "why": "not machine-written governed state"} in out
    [late] = [u for u in out if u["path"] == "docs/decisions/REGISTER.md"]
    assert late["why"].startswith("written after this pass reconciled (class decision_register)")


def test_a_reconcile_that_left_nothing_and_saw_nothing_later_adds_nothing(tmp_path, monkeypatch):
    p = _repo(tmp_path)
    monkeypatch.setattr(CMD, "_registered_files", lambda driver, database: set())
    assert CMD._unreconciled(p, {}, None, "db", {"commits": [], "unreconciled": []}) == []


# ============================================================================ 9ba1d312: the reference class

ESTIMATE = """import sys
p = sys.argv[1]
if p.endswith('unreadable.md'):
    print('cannot read the record', file=sys.stderr); sys.exit(2)
print('class build: 255 task(s); actual median 245k')
print('own estimate 1.00M, 4.07 x the class median for ' + p.rsplit('/', 1)[-1])
"""


def _cfg(tmp_path, **block):
    (tmp_path / "estimate.py").write_text(ESTIMATE)
    return {"registration": {"reference_class": {"command": [sys.executable, str(tmp_path / "estimate.py"),
                                                             "{task}"], **block}}}


def test_the_declared_command_is_printed_beside_the_estimate(tmp_path):
    task = tmp_path / "2026-11-29_T-1_x.md"
    task.write_text("# T-1: x\n\n**Spend:** est. 1.0M\n")
    out = RC.render(tmp_path, _cfg(tmp_path), task)
    assert out.startswith(RC.HEADER)
    assert "  own estimate 1.00M, 4.07 x the class median for 2026-11-29_T-1_x.md" in out


def test_exit_2_and_a_missing_program_are_printed_as_not_read_and_never_raise(tmp_path):
    bad = tmp_path / "unreadable.md"
    bad.write_text("# T-2\n")
    assert RC.render(tmp_path, _cfg(tmp_path), bad) == "Reference class: not read (exit 2): cannot read the record"
    gone = {"registration": {"reference_class": {"command": ["/nonexistent/python", "{task}"]}}}
    assert RC.render(tmp_path, gone, bad).startswith("Reference class: not read: `/nonexistent/python` could not")


def test_no_block_prints_nothing_and_a_malformed_one_says_so(tmp_path):
    t = tmp_path / "t.md"
    t.write_text("# t\n")
    assert RC.render(tmp_path, {}, t) is None
    out = RC.render(tmp_path, {"registration": {"reference_class": {"command": ["x"]}}}, t)
    assert out.startswith("Reference class: not read: configuration invalid") and "{task}" in out


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_cc_register_prints_the_reference_class(tmp_path, neo4j_driver):
    """Through `register_task_file`, as `seldon cc register`, `seldon cc file` and both MCP tools call it."""
    from seldon.commands.cc import _get_domain_config, register_task_file
    from tests.testdb import TEST_DATABASE
    p = _repo(tmp_path)
    (p / "cc_tasks").mkdir()
    task = p / "cc_tasks" / "2026-11-29_T-9_a_task.md"
    task.write_text("# T-9: a task\n\n**Spend:** est. 1.0M\n\n## Steps\n\nDo it.\n")
    subprocess.run(["git", "add", "-A"], cwd=p, check=True)
    subprocess.run(["git", "commit", "-qm", "task"], cwd=p, check=True)
    config = {**_cfg(tmp_path), "project": {"name": "r", "domain": "research"}, "neo4j": {"database": TEST_DATABASE}, "event_store": {"path": "seldon_events.jsonl"}}
    said = []
    out = register_task_file(project_dir=p, config=config, driver=neo4j_driver, database=TEST_DATABASE,
                             domain_config=_get_domain_config(config), session_id=None, task_path=task,
                             emit=said.append)
    assert out["reference_class"] and out["reference_class"].startswith(RC.HEADER)
    assert out["reference_class"] in said
