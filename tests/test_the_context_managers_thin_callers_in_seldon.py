"""SEL-246: the context manager's thin callers in seldon (factory DN-029 section 2 and task 4).

`cc_tasks/2026-12-13_SEL-246_the_context_managers_thin_callers_in_seldon.md`. seldon calls factory's context manager
through one configured command, `recall.context_command`, and never imports it. These tests use a stand-in command
that prints fixed JSON (the shape factory's `scripts/context_manager.py launch` prints, FAC-426 "What was built"), so
nothing here reads factory's code:

* the key set: `task_prompt_block` prints the unit's sections in its order, and the launch record carries the command,
  its exit and the source ids it printed;
* the key unset: no section, and the record says `context_command: unset` (DN-029 section 2);
* the command exits 2, or prints what is not the shape: no section, the launch goes on, and the record carries the exit
  and the first line of stderr (FAC-426 "W4 needs": a recorded absence, never a silent fallback);
* `_session_settings` places the unit's `reader_command` as a `PostToolUseFailure` command hook when the launch returned
  one and nothing when it did not, the `Stop` and `PermissionDenied` hooks unchanged;
* after the session, the push file is folded into one `recall_pushed` record; a missing file is zero pushes.
"""
from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import recall as RC

HEADING_A = "Lessons (AD-036-R54): active lessons that apply to this session."
HEADING_B = "A second section, printed after the first."
LINES_A = ["seldon:LESSON-004 (2026-12-13): the guard refuses a compound git command. (source: x)",
           "seldon:LESSON-002 (2026-12-12): a check line runs with no shell. (source: y)"]
LINES_B = ["factory:LESSON-009 (2026-12-13): a third lesson. (source: z)"]


def _unit_output(log_dir: str) -> dict:
    """What factory's unit prints (FAC-426): sections, the index and pushes paths, and the exact reader line."""
    return {"moment": "launch", "repository": "seldon",
            "sections": [{"heading": HEADING_A, "lines": LINES_A,
                          "source_ids": ["seldon:LESSON-004", "seldon:LESSON-002"]},
                         {"heading": HEADING_B, "lines": LINES_B, "source_ids": ["factory:LESSON-009"]}],
            "index": f"{log_dir}/context_index.json", "pushes": f"{log_dir}/context_pushes.jsonl",
            "reader_command": ["/usr/bin/python3", "/opt/unit/context_manager_reader.py", "--index",
                               f"{log_dir}/context_index.json", "--pushes", f"{log_dir}/context_pushes.jsonl"]}


STAND_IN = """\
import json, sys
from pathlib import Path
req = json.loads(sys.stdin.read())
mode = sys.argv[1]
Path(req["session_log_dir"], "request.json").write_text(json.dumps(req))
if mode == "fail":
    print("context_manager: the register /x/register does not verify", file=sys.stderr)
    print("a second stderr line", file=sys.stderr)
    sys.exit(2)
if mode == "garbage":
    print("this is not JSON")
    sys.exit(0)
if mode == "wrong_shape":
    print(json.dumps({"sections": [{"heading": "h", "lines": "not a list", "source_ids": []}]}))
    sys.exit(0)
out = json.loads(Path(sys.argv[2]).read_text().replace("@LOG@", req["session_log_dir"]))
if mode == "no_reader":
    out.pop("reader_command")
if len(sys.argv) > 3:
    # A session's reader, run ahead of time: the lines it would append to the push file.
    Path(out["pushes"]).write_text(Path(sys.argv[3]).read_text())
print(json.dumps(out, indent=1))
"""


def _stand_in(tmp_path: Path, mode: str = "ok", pushes: str | None = None) -> str:
    script = tmp_path / "stand_in_context_manager.py"
    script.write_text(STAND_IN, encoding="utf-8")
    fixed = tmp_path / "unit_output.json"
    fixed.write_text(json.dumps(_unit_output("@LOG@")), encoding="utf-8")
    argv = [sys.executable, str(script), mode, str(fixed)]
    if pushes is not None:
        pf = tmp_path / "pushes_fixture.jsonl"
        pf.write_text(pushes, encoding="utf-8")
        argv.append(str(pf))
    return shlex.join(argv)


def _config(command: str | None, timeout_s=30) -> dict:
    block = {} if command is None else {"context_command": command, "context_timeout_s": timeout_s}
    return {"recall": block}


def _task(tmp_path: Path) -> Path:
    t = tmp_path / "cc_tasks" / "2026-12-13_T-1_a_task.md"
    t.parent.mkdir(parents=True, exist_ok=True)
    t.write_text("# T-1: a task\n\n**Touches:** seldon/core/recall.py\n", encoding="utf-8")
    return t


def _launch(tmp_path: Path, config: dict) -> dict:
    log = tmp_path / "logs" / "context" / "child-1"
    log.mkdir(parents=True, exist_ok=True)
    return RC.context_launch(config, task_file=_task(tmp_path), repository="seldon", session_log_dir=log,
                             cwd=tmp_path)


# ============================================================================ the key set

def test_the_unit_s_sections_are_printed_in_its_order_after_the_recall_block(tmp_path):
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path)))
    assert ctx["exit"] == 0, ctx
    block = RC.task_prompt_block(tmp_path, None, context=ctx)
    a, b = block.index(HEADING_A), block.index(HEADING_B)
    assert a < block.index(LINES_A[0]) < block.index(LINES_A[1]) < b < block.index(LINES_B[0])
    # The request is DN-029 section 2's: task file, moment, repository, session log directory.
    req = json.loads((tmp_path / "logs" / "context" / "child-1" / "request.json").read_text())
    assert req == {"task_file": str((tmp_path / "cc_tasks" / "2026-12-13_T-1_a_task.md").resolve()),
                   "moment": "launch", "repository": "seldon",
                   "session_log_dir": str(tmp_path / "logs" / "context" / "child-1")}


def test_the_sections_follow_the_recall_block_that_is_unchanged(tmp_path):
    from seldon.core.events import append_event, make_event
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "seldon.yaml").write_text(yaml.safe_dump({"event_store": {"path": "seldon_events.jsonl"}}))
    tid = "aaaa0000-0000-4000-8000-000000000001"
    append_event(tmp_path, make_event(RC.EVENT_LISTED, "cc", "accepted", {"task_id": tid, "hits": []}))
    before = RC.task_prompt_block(tmp_path, tid)
    assert before.startswith(RC.PROMPT_HEAD) and "Recall: none" in before
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path)))
    after = RC.task_prompt_block(tmp_path, tid, context=ctx)
    assert after.startswith(before) and HEADING_A in after[len(before):]


def test_the_launch_record_carries_the_command_its_exit_and_the_source_ids(tmp_path):
    cmd = _stand_in(tmp_path)
    ctx = _launch(tmp_path, _config(cmd))
    rec = RC.context_event_fields(ctx)
    assert rec["context_command"] == cmd and rec["exit"] == 0
    assert rec["source_ids"] == ["seldon:LESSON-004", "seldon:LESSON-002", "factory:LESSON-009"]
    assert "sections" not in rec            # the lines are the prompt's; the record names their ids
    assert rec["reader_command"] == RC.reader_argv(ctx)


def test_worktree_prompt_carries_the_sections_ahead_of_the_dispatch_line(tmp_path):
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path)))
    prompt = W.worktree_prompt("cc_tasks/2026-12-13_T-1_a_task.md", tmp_path, None, context=ctx)
    assert prompt.index(HEADING_A) < prompt.index("Read CLAUDE.md")


# ============================================================================ the key unset

def test_an_unset_key_prints_no_section_and_is_recorded_unset(tmp_path):
    for config in (_config(None), {}, {"recall": {"top_n": 8}}):
        ctx = _launch(tmp_path, config)
        assert ctx == {"context_command": RC.CONTEXT_UNSET}
        assert RC.context_block(ctx) == ""
        assert RC.reader_argv(ctx) is None
        assert RC.context_event_fields(ctx) == {"context_command": "unset"}


def test_a_referenced_block_s_command_is_not_inherited(tmp_path):
    """DN-029 section 2: the command is set in each repository's own seldon.yaml; another's `ref:` does not carry it."""
    ctx = _launch(tmp_path, {"recall": {"ref": "../seldon/seldon.yaml#recall"}})
    assert ctx == {"context_command": RC.CONTEXT_UNSET}


# ============================================================================ the command fails

@pytest.mark.parametrize("mode", ["fail", "garbage", "wrong_shape"])
def test_a_failed_or_misshapen_command_is_a_recorded_absence(tmp_path, mode):
    cmd = _stand_in(tmp_path, mode)
    ctx = _launch(tmp_path, _config(cmd))
    assert RC.context_block(ctx) == "" and RC.reader_argv(ctx) is None
    rec = RC.context_event_fields(ctx)
    assert rec["context_command"] == cmd and rec["error"]
    if mode == "fail":
        assert rec["exit"] == 2
        assert rec["stderr"] == "context_manager: the register /x/register does not verify"
    else:
        assert rec["exit"] == 0 and "shape" in rec["error"]


def test_a_command_that_cannot_start_or_times_out_is_a_recorded_absence(tmp_path):
    ctx = _launch(tmp_path, _config(str(tmp_path / "no_such_unit")))
    assert ctx["exit"] is None and "could not start" in ctx["error"] and RC.context_block(ctx) == ""
    slow = shlex.join([sys.executable, "-c", "import time; time.sleep(5)"])
    ctx = _launch(tmp_path, _config(slow, timeout_s=0.5))
    assert ctx["exit"] is None and "timed out after 0.5 s" in ctx["error"]


def test_a_malformed_timeout_is_a_recorded_absence_not_a_stopped_launch(tmp_path):
    for bad in ({"context_command": "x"}, {"context_command": "x", "context_timeout_s": 0},
                {"context_command": "x", "context_timeout_s": "soon"}, {"context_command": ["x"],
                                                                         "context_timeout_s": 5}):
        ctx = _launch(tmp_path, {"recall": bad})
        assert ctx["exit"] is None
        assert RC.CONTEXT_TIMEOUT_KEY in ctx["error"] or RC.CONTEXT_COMMAND_KEY in ctx["error"]
        assert RC.context_block(ctx) == ""


def test_the_dispatcher_s_launch_call_names_a_per_launch_directory_and_never_raises(tmp_path):
    p = tmp_path / "proj"
    _task(p)
    cfg = {"log_dir": "logs/dispatch"}
    ctx = S._context_for_launch(p, _config(_stand_in(tmp_path, "fail")), cfg,
                                "cc_tasks/2026-12-13_T-1_a_task.md", "child-9")
    assert ctx["exit"] == 2
    assert (p / "logs" / "dispatch" / RC.CONTEXT_LOG_SUBDIR / "child-9").is_dir()


# ============================================================================ the reader's hook

def test_the_reader_is_placed_as_a_post_tool_use_failure_hook_and_the_others_are_unchanged(tmp_path):
    p = tmp_path
    cfg = {}
    base = S._session_settings(p, cfg)
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path)))
    placed = S._session_settings(p, cfg, reader_command=RC.reader_argv(ctx))
    hook = placed["hooks"]["PostToolUseFailure"][0]["hooks"][0]
    assert hook == {"type": "command", "command": shlex.join(_unit_output(
        str(tmp_path / "logs" / "context" / "child-1"))["reader_command"])}
    for name in ("Stop", "PermissionDenied", "PreToolUse"):
        assert placed["hooks"][name] == base["hooks"][name]
    assert "PostToolUseFailure" not in base["hooks"]


def test_no_reader_is_placed_when_the_launch_returned_none(tmp_path):
    for ctx in ({"context_command": "unset"}, _launch(tmp_path, _config(_stand_in(tmp_path, "no_reader"))),
                _launch(tmp_path, _config(_stand_in(tmp_path, "fail")))):
        assert "PostToolUseFailure" not in S._session_settings(tmp_path, {}, reader_command=RC.reader_argv(ctx))["hooks"]


def test_the_context_rides_the_worktree_lease_to_the_supervisor():
    assert "context" in W.LEASE_EXTRA_KEYS


# ============================================================================ the fold

PUSH = {"at": "2026-12-13T17:00:00.000+00:00", "hook_event": "PostToolUseFailure", "key": "check_needs_shell",
        "lesson_id": "seldon:LESSON-002", "record": "push", "session_id": "s1", "tool_name": "Bash",
        "tool_use_id": "t1"}
FAILURE = {"at": "2026-12-13T17:01:00.000+00:00", "record": "read_failure", "what": "index_missing",
           "path": "/x/context_index.json", "detail": "no per-launch index at this path", "session_id": "s1",
           "tool_use_id": "t2", "hook_event": "PostToolUseFailure"}


def test_the_push_file_is_folded_into_one_recall_pushed_payload(tmp_path):
    lines = "\n".join(json.dumps(r) for r in (PUSH, FAILURE, {**FAILURE, "what": "payload_unreadable"})) + \
        "\nnot json\n"
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path, pushes=lines)))
    out = RC.fold_pushes(ctx, task_id="T", child_session_id="child-1")
    assert out["task_id"] == "T" and out["child_session_id"] == "child-1" and out["pushes_file_present"] is True
    assert out["pushed"] == 1
    assert out["lessons"] == [{"lesson_id": "seldon:LESSON-002", "at": PUSH["at"], "hook_event": "PostToolUseFailure",
                               "key": "check_needs_shell", "session_id": "s1", "tool_name": "Bash",
                               "tool_use_id": "t1"}]
    assert sorted(out["failures"]) == ["index_missing", "payload_unreadable", "push_line_unreadable"]
    assert out["failures"]["index_missing"][0]["detail"] == FAILURE["detail"]


def test_a_missing_push_file_is_zero_pushes_not_an_error(tmp_path):
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path)))
    out = RC.fold_pushes(ctx, task_id="T", child_session_id="child-1")
    assert out["pushed"] == 0 and out["lessons"] == [] and out["failures"] == {}
    assert out["pushes_file_present"] is False


def test_no_fold_for_a_launch_that_placed_no_reader(tmp_path):
    assert RC.fold_pushes({"context_command": "unset"}, task_id="T", child_session_id="c") is None
    assert RC.fold_pushes(None, task_id="T", child_session_id="c") is None


def test_recall_pushed_is_an_audit_only_event():
    from seldon.core import sync
    assert RC.EVENT_PUSHED == "recall_pushed" and RC.EVENT_PUSHED in sync._AUDIT_ONLY_EVENT_TYPES


def test_the_finish_writes_the_recall_pushed_record(tmp_path, monkeypatch):
    """`finish_session` folds the launch's push file first, whatever the finish then decides."""
    lines = json.dumps(PUSH) + "\n"
    ctx = _launch(tmp_path, _config(_stand_in(tmp_path, pushes=lines)))
    emitted = []
    monkeypatch.setattr(S, "_emit", lambda project_dir, sid, et, payload: emitted.append((et, payload)))
    W._fold_context(tmp_path, "sess", "T", {"child_session_id": "child-1", "context": ctx})
    assert [e for e, _ in emitted] == [RC.EVENT_PUSHED] and emitted[0][1]["pushed"] == 1
    emitted.clear()
    W._fold_context(tmp_path, "sess", "T", {"child_session_id": "child-1"})
    assert emitted == []


# ============================================================================ end to end, one real dispatch pass

#: The parallel mode's project block and task header (`tests/test_sel097_writes_edge_dispatch.py`'s), so the launch runs
#: through `_start_claimed` and a supervisor process that reads the context from the worktree lease.
PARALLEL = {"max_parallel": 3, "gate_command": "true", "resources": {"neo4j": {"paths": []}},
            "merge_lock_timeout_s": 60, "gate_timeout_s": 60}
NONEXCL = "**Exclusive:** no\n**Touches:** out/ctx/\n"
#: How long the parallel case waits for its supervisor to finish the task and release its lease.
SETTLE_S = 90


def _settled(p, driver, name):
    from tests.dispatch_scaffold import task_states
    leases = D.worktree_leases(p, {"lease_dir": ".seldon/leases"})
    return task_states(driver).get(name) not in ("in_progress", None) and not any(x["held"] for x in leases)


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("mode", ["serial", "parallel"])
def test_one_launch_prints_the_sections_places_the_reader_records_and_folds(tmp_path, neo4j_driver, monkeypatch,
                                                                          mode):
    import time
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import qc
    from seldon.core.events import read_events
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import (RESEARCH_YAML, SELDON_REPO, add_task, git, make_project, register,
                                         run_cli, task_states, write_stub)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(
        [str(SELDON_REPO)] + [x for x in os.environ.get("PYTHONPATH", "").split(os.pathsep) if x]))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    # Stands in for an accepted parallel opt-in naming the scaffold project, as the parallel dispatch tests do.
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    dc = load_domain_config(RESEARCH_YAML)
    p = make_project(tmp_path, dispatch_extra=PARALLEL if mode == "parallel" else None)
    add_task(p, "T-ctx", NONEXCL if mode == "parallel" else "")
    tid = register(p, neo4j_driver, dc, "T-ctx", "2026-12-13T01:00:00Z")
    stand_in = _stand_in(tmp_path, pushes=json.dumps(PUSH) + "\n")
    conf = yaml.safe_load((p / "seldon.yaml").read_text())
    conf["recall"] = {"context_command": stand_in, "context_timeout_s": 30}
    (p / "seldon.yaml").write_text(yaml.safe_dump(conf), encoding="utf-8")
    git(p, "commit", "-q", "-am", "context command")
    git(p, "push", "-q")
    write_stub(p, {"T-ctx": {}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    if mode == "parallel":
        deadline = time.monotonic() + SETTLE_S
        while not _settled(p, neo4j_driver, "T-ctx") and time.monotonic() < deadline:
            time.sleep(0.25)
        sup = p / "logs" / "dispatch" / "T-ctx.supervisor.log"
        assert _settled(p, neo4j_driver, "T-ctx"), (task_states(neo4j_driver),
                                                    sup.read_text() if sup.exists() else "(no supervisor log)")
    events = read_events(p)
    launched = [e["payload"] for e in events if e["event_type"] == D.EVENT_LAUNCHED]
    assert len(launched) == 1, res.output
    rec = launched[0]["context"]
    assert rec["context_command"] == stand_in and rec["exit"] == 0
    assert rec["source_ids"] == ["seldon:LESSON-004", "seldon:LESSON-002", "factory:LESSON-009"]
    # One call per launch: the stand-in writes its request into the per-launch directory once.
    ctx_dirs = list((p / "logs" / "dispatch" / RC.CONTEXT_LOG_SUBDIR).iterdir())
    assert [d.name for d in ctx_dirs] == [launched[0]["child_session_id"]]
    log = (p / "logs" / "dispatch" / "T-ctx.log").read_text()
    assert HEADING_A in log and LINES_B[0] in log
    assert "PostToolUseFailure" in log and "context_manager_reader.py" in log
    pushed = [e["payload"] for e in events if e["event_type"] == RC.EVENT_PUSHED]
    assert len(pushed) == 1 and pushed[0]["task_id"] == tid and pushed[0]["pushed"] == 1
    assert pushed[0]["child_session_id"] == launched[0]["child_session_id"]
