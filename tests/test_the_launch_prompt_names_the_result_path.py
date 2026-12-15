"""SEL-255 (answers filing 99290a06; factory FAC-03 ask (a)): the launch prompt names the RESULT path the finish reads.

A dispatched session that finished every Part, passed every Stop-gate check and exited 0 was still recorded
`session_failed` because it wrote no `cc_tasks/<stem>_RESULT.md`: the launch prompt named the task file and its
addenda and never that path (icsp_notebook ICSP-013, `dispatch_finished` 27c30ef1, 2026-12-13T20:53:09Z; factory FAC-01
and FAC-02). The prompt now takes the path from the one function every finish site reads it through
(`dispatch.finish_result_rel`), so the instruction and the check cannot drift (Design by Contract: the postcondition the
caller checks is stated in the interface the callee is handed; `docs/evidence/launch_prompt_result_path/decision.md`).
"""
from __future__ import annotations

import ast
from pathlib import Path

import seldon.commands.dispatch as S
import seldon.commands.dispatch_worktree as W

REPO = Path(__file__).resolve().parents[1]
STEM = "2026-12-15_T-1_a_task_whose_file_names_no_result_path"
REL = f"cc_tasks/{STEM}.md"


def test_the_rendered_launch_prompt_names_the_exact_path_the_finish_reads(tmp_path):
    prompt = W.worktree_prompt(REL, tmp_path, None)
    assert S.finish_result_rel(STEM) == f"cc_tasks/{STEM}_RESULT.md"
    assert S.finish_result_rel(STEM) in prompt
    # Its own clause, right after the operator's dispatch line (kept verbatim) and before the worktree clause.
    line = S.DISPATCH_LINE.format(rel=REL, stem=STEM)
    assert line + " " + S.result_clause(REL) + " " + W.WORKTREE_CLAUSE.format(primary=tmp_path) in prompt
    assert S.result_clause(REL) == (f"Write this task's RESULT at cc_tasks/{STEM}_RESULT.md and commit it: the "
                                    "finish reads that path and no other, whatever name the task file gives it.")


def test_the_prompt_takes_the_path_from_the_finishs_function(tmp_path, monkeypatch):
    """Change the function and the prompt follows it: the prompt has no copy of its own to drift."""
    monkeypatch.setattr(S, "finish_result_rel", lambda stem: f"elsewhere/{stem}_DONE.md")
    prompt = W.worktree_prompt(REL, tmp_path, None)
    assert f"elsewhere/{STEM}_DONE.md" in prompt
    assert f"cc_tasks/{STEM}_RESULT.md" not in prompt


def test_the_finish_reads_the_path_through_the_same_function(tmp_path, monkeypatch):
    """Change the function and the finish's `result_present` reading follows it (the lost-supervisor finish, whose
    reading is reachable without a live session; the ordinary finish shares the function by the source check below)."""
    import seldon.core.events as EV

    monkeypatch.setattr(S, "finish_result_rel", lambda stem: f"elsewhere/{stem}_DONE.md")
    (tmp_path / "wt").mkdir()
    named = {"event_type": W.EVENT_WORKTREE_NAMED,
             "payload": {"task_id": "t1", "child_session_id": "c1", "worktree": "wt", "branch": "b1"}}
    monkeypatch.setattr(EV, "read_events", lambda project_dir: [named])
    asked = []
    monkeypatch.setattr(W.WT, "show", lambda project_dir, branch, rel: asked.append(rel) or "x")
    monkeypatch.setattr(W.S, "_gate_reading", lambda *a, **k: {"verdict": "pass"})
    monkeypatch.setattr(W.S, "_state_of", lambda *a, **k: "in_progress")
    monkeypatch.setattr(W, "launch_hard_stops", lambda *a, **k: [])
    monkeypatch.setattr(W, "launch_andon_stops", lambda *a, **k: [])
    out = W.lost_landing(tmp_path, {"log_dir": "logs"}, None, None, "t1", "c1", STEM, REL)
    assert asked == [f"elsewhere/{STEM}_DONE.md"], asked
    assert out["result_present"] is True


def _result_path_literals(path: Path) -> list:
    """Every string constant or f-string in `path` that builds a `_RESULT.md` path (docstrings and comments excluded)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docstrings.add(id(first.value))
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            text = "".join(v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
            if "_RESULT.md" in text:
                hits.append(node.lineno)
                for v in node.values:
                    docstrings.add(id(v))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings \
                and "_RESULT.md" in node.value:
            hits.append(node.lineno)
    return sorted(set(hits))


def test_no_finish_site_builds_the_path_itself():
    """The prompt and every finish site read one function; a second spelling anywhere in the dispatcher is the drift."""
    template_line = S.RESULT_REL_TEMPLATE
    assert template_line == "cc_tasks/{stem}_RESULT.md"
    in_dispatch = _result_path_literals(REPO / "seldon/commands/dispatch.py")
    assert len(in_dispatch) == 1, f"seldon/commands/dispatch.py builds a RESULT path at lines {in_dispatch}"
    assert _result_path_literals(REPO / "seldon/commands/dispatch_worktree.py") == [], \
        "seldon/commands/dispatch_worktree.py builds a RESULT path itself; use S.finish_result_rel"
