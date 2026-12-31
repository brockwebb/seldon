"""SEL-392 (filing de071b38): a refused Stop round that changed nothing ends the session, whatever its checks printed.

LOOP-001 compares what the checks printed. A check that prints a random temp root, shuffles its tests or counts another
selection of them prints something new on every run, so no round repeated and five sessions ran to the CLI's own cap
(factory DIAG-053). The gate now also compares what the session did: the same rows with the same ends, and the same
commit in a clean tree. The reading and the decision: `docs/evidence/a_round_that_changed_nothing/`.

The first half reads planted rounds in a scratch repository (no Neo4j, no model call); the second drives the dispatcher:
a session let go on a red gate reaches main only on a gate that passes, and main's red is classed so that code re-gates it.
"""
from __future__ import annotations

import itertools
import json
import subprocess
import sys
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests import stations_scaffold as F
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

MINE, OTHER = "tests/test_mine.py", "tests/test_other.py"
_PRINTED = itertools.count()


def _git(tree: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=tree, check=True,
                          capture_output=True, text=True).stdout.strip()


def _commit(tree: Path, text: str) -> str:
    (tree / "work.txt").write_text(text, encoding="utf-8")
    _git(tree, "add", "work.txt")
    _git(tree, "commit", "-q", "-m", text)
    return _git(tree, "rev-parse", "HEAD")


@pytest.fixture
def proj(tmp_path):
    """A planted project whose session works in a repository of its own, with Part A recorded."""
    p = F.make_project(tmp_path)
    F.launch(p, session_id="child-1")
    F.write_log(p, 1000)
    F.record(p, Q.EVENT_PART_COMPLETE, {"part": "A", "planned_share": 0.5, "tokens": 10})
    tree = tmp_path / "tree"
    tree.mkdir()
    _git(tree, "init", "-q")
    _commit(tree, "first")
    return p, tree


def _shuffled(exit_code: int = 1):
    """A runner whose output is new on every call, as a shuffled test order or a random temp root makes it."""
    def run(command, cwd, timeout_s, **kw):
        text = f"run number-{next(_PRINTED)}"
        return {"command": command, "outcome": "fail" if exit_code else "pass", "exit": exit_code, "tail": text,
                "output_sha256": Q.output_fingerprint(exit_code, text, "", [])}
    return run


def _red(files=(MINE,), tail="1 failed", reason="bounded: budget: 16 file(s)", outcome="fail", exit_code=1) -> dict:
    return {"tier": GP.TIER_SCOPED, "reason": reason, "outcome": outcome, "exit_code": exit_code,
            "failed_files": list(files), "tail": tail, "gate_run": "g"}


def _round(p: Path, tree: Path, *, run=None, dirt=(), gate=None) -> dict:
    """One Stop of the session, recorded as the hook records it."""
    evs = F.events(p)
    out = Q.stop_gate(p, Q.last_launch(evs, F.TASK_ID), evs, Q.load_stations_config(D.load_dispatch_config(p)), tree,
                      "worktree-t", run=run or _shuffled(), gate=gate, dirt=None if dirt is None else list(dirt))
    append_event(p, make_event(Q.EVENT_STOP_GATE, "cc", "accepted", out["record"]))
    return out


# ================================================================================================ the comparison

def test_a_round_that_changed_nothing_lets_the_session_go_though_its_output_differs(proj):
    first, second = _round(*proj), _round(*proj)
    assert first["block"] and first["record"]["verdict"] == "block"
    assert second["record"]["fingerprint"] != first["record"]["fingerprint"], "the outputs do differ"
    assert not second["block"] and second["record"]["verdict"] == "no_progress", second["record"]
    assert second["record"]["no_progress"] == {"rounds": [1, 2], "by": "unchanged_tree"}


def test_the_record_holds_the_commit_the_round_was_gated_on(proj):
    p, tree = proj
    assert _round(p, tree)["record"]["commit"] == _git(tree, "rev-parse", "HEAD")
    head = _commit(tree, "second")
    assert _round(p, tree)["record"]["commit"] == head


def test_a_session_that_committed_since_the_last_round_is_not_let_go(proj):
    p, tree = proj
    _round(p, tree)
    for text in ("second", "third"):
        _commit(tree, text)
        out = _round(p, tree)
        assert out["block"] and out["record"]["verdict"] == "block", out["record"]


@pytest.mark.parametrize("before, after", [((), ("work.txt",)), (("work.txt",), ()), (("work.txt",), ("work.txt",)),
                                           (None, None)])
def test_a_tree_that_is_not_known_to_be_clean_both_times_is_not_called_unchanged(proj, before, after):
    """The commit does not say what an uncommitted file holds, and None is a tree nobody read."""
    p, tree = proj
    _round(p, tree, dirt=before)
    out = _round(p, tree, dirt=after)
    assert out["record"]["verdict"] == "block", out["record"]


def test_a_tree_with_no_commit_to_read_is_not_called_unchanged(proj, tmp_path):
    p, _tree = proj
    bare = tmp_path / "no_repository"
    bare.mkdir()
    first, second = _round(p, bare), _round(p, bare)
    assert first["record"]["commit"] is None and second["record"]["verdict"] == "block"


def test_a_check_that_ends_differently_is_not_the_same_round(proj):
    p, tree = proj
    _round(p, tree, run=_shuffled(1))
    assert _round(p, tree, run=_shuffled(2))["record"]["verdict"] == "block"


def test_a_part_recorded_since_the_last_round_is_progress_the_tree_does_not_show(proj):
    p, tree = proj
    _round(p, tree)
    F.record(p, Q.EVENT_PART_COMPLETE, {"part": "B", "planned_share": 0.5, "tokens": 20})
    assert _round(p, tree)["record"]["verdict"] == "block"


def test_the_gates_count_and_its_plans_words_do_not_make_a_new_round(proj):
    """SEL-387R, rounds 2 and 3: one commit, one failed file, `220 passed` of 17 files and `235 passed` of 16."""
    p, tree = proj
    ok = _shuffled(0)
    _round(p, tree, run=ok, gate=_red(tail="1 failed, 220 passed", reason="bounded: budget: 17 file(s)"))
    out = _round(p, tree, run=ok, gate=_red(tail="1 failed, 235 passed"))
    assert out["record"]["verdict"] == "no_progress" and not out["block"], out["record"]


def test_a_gate_that_failed_on_other_files_is_a_new_round(proj):
    p, tree = proj
    _round(p, tree, gate=_red((MINE,)))
    assert _round(p, tree, gate=_red((OTHER,)))["record"]["verdict"] == "block"


def test_a_red_gate_that_names_no_file_is_still_compared_by_what_it_printed(proj):
    """A crash or a timeout names no file, so two of them are not known to be one failure."""
    p, tree = proj
    _round(p, tree, gate=_red((), tail="the recorder did not load", exit_code=120))
    assert _round(p, tree, gate=_red((), tail="the disk is full", exit_code=120))["record"]["verdict"] == "block"
    assert _round(p, tree, gate=_red((), tail="the disk is full", exit_code=120))["record"]["verdict"] == "no_progress"


def test_a_round_recorded_by_an_earlier_release_is_compared_by_its_output_alone(proj):
    p, tree = proj
    record = dict(_round(p, tree)["record"])
    for key in ("commit", "rows_fingerprint"):
        del record[key]
    append_event(p, make_event(Q.EVENT_STOP_GATE, "cc", "accepted", record))
    assert _round(p, tree)["record"]["verdict"] == "block"


def test_the_refusal_says_what_lets_the_session_go(proj):
    reason = _round(*proj)["reason"]
    assert "same rows" in reason and "committed nothing" in reason and "`no_progress`" in reason, reason
    assert "NOT merged" in reason and "gates it again" in reason, reason


# ============================================================= a branch let go is not merged on a gate that did not pass

KEPT = {"source": "kept_regate", "regate_id": "r", "checks": 1}


@pytest.mark.parametrize("gate, short", [(_red(), True), (_red(outcome="timeout", exit_code=None), True),
                                         (_red((), outcome="pass", exit_code=0), False), (None, False)])
def test_a_kept_branchs_checks_are_no_evidence_over_a_scoped_gate_that_was_red(gate, short):
    record = {"gate": gate} if gate else {}
    assert CG.ruled_short(KEPT, record) is short
    assert not CG.ruled_short({"source": "merge_gate", "gate": {"ok": True}}, record)


GATE = {"slices": [{"name": "docs", "paths": ["docs/**", "cc_tasks/**", "seldon_events.jsonl"], "tests": [MINE]}],
        "test_command": f"{sys.executable} -m pytest -q -p no:cacheprovider {{tests}}"}
FILES = {"docs/README.md": "docs\n", "state.txt": "bad\n",
         MINE: "from pathlib import Path\n\n\ndef test_state():\n"
               "    assert (Path(__file__).parents[1] / 'state.txt').read_text() == 'ok\\n'\n"}
PART = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n{line}"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _seed(p: Path, **payload) -> dict:
    """One gate record of main's head, committed as the dispatcher commits its own."""
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    ev = make_event(GP.EVENT_GATE_RUN, "t", "accepted", {"commit": head, "base": head, "seconds": 1.0, "tree": "seed",
                                                         "change_set": "seed", **payload})
    with (p / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev) + "\n")
    git(p, "add", "seldon_events.jsonl")
    git(p, "commit", "-q", "-m", "a gate record")
    return ev


def _finishes(p):
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("line", ["- `check: test -f docs/a.md`\n", "- `judgment:` it reads well.\n"],
                         ids=["with_a_check", "with_no_check"])
def test_a_session_let_go_on_mains_red_is_gated_again_classed_mains_and_merged_once_main_is_repaired(
        tmp_path, neo4j_driver, dc, line):
    p = make_project(tmp_path, dispatch_extra={"gate_command": "false", "gate": GATE})
    for rel, text in FILES.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    with (p / ".gitignore").open("a", encoding="utf-8") as fh:
        fh.write("__pycache__/\n")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "main is red on one file")
    _seed(p, call_site="merge_gate", tier="full", outcome="pass")
    _seed(p, call_site="merge_gate", tier="scoped", outcome="fail", failed_files=[MINE], task_id="another-task")
    add_task(p, "a", PART.format(line=line))
    register(p, neo4j_driver, dc, "a", "2026-12-30T00:00:01Z")
    write_stub(p, {"a": {"write": {"docs/a.md": "a\n"}, "worktree_name": "a", "part_complete": ["A"],
                         "stop_hook": True}})
    _once(p)
    assert _finishes(p)[0]["outcome"] == "stop_gate_unpassed", _finishes(p)[0]

    _once(p)
    fin = _finishes(p)[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    assert fin["merge"]["red_class"]["class"] == GP.RED_MAIN, fin["merge"]
    assert git(p, "cat-file", "-e", "main:docs/a.md", check=False).returncode != 0, "it merged on a red gate"

    (p / "state.txt").write_text("ok\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "main's file is repaired")
    _seed(p, call_site=GP.CALL_SITE_RED_ALONE, tier="scoped", outcome="pass", failed_files=[], tests=[MINE])
    _once(p)
    fin = _finishes(p)[-1]
    assert fin["outcome"] == "merged" and fin["merge"]["gate_evidence"]["source"] == "merge_gate", fin
