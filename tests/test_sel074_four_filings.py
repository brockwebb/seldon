"""SEL-074 Part A: four open filings, each with a test that failed before its fix.

`cc_tasks/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_
protected_paths_and_fc26.md` and its ADDENDUM 01. The filings (each `cc_tasks/2026-11-29_filing_from_<consumer>_...md`):

- `d1a92cfa` (aacps-ai-policy): a task that answers two filings can return and close only one. The `**Answers:**`
  header takes a list and `seldon cc return --answers` repeats and adds; the one return closes every filing it
  answers (AD-036 ADDENDUM 19, AD-036-R16 and R18 amended). The two live cases are aacps AP-10 (380fd425) and
  hazbrief-mcp HB-249 (fcb996b5), whose second run was refused `answers_unresolved`.
- `b5456536` (factory): the held ring reached the operator for a coordinator check-in. A coordination-lane task's ring
  is recorded for the coordinator and does not run `notify` (AD-038 ADDENDUM 22, AD-038-R36 amended), and the
  merge-specific remedy now matches the reason the dispatcher writes (`dispatcher: merge_blocked ...`).
- `4d672464` (factory): the dashboard puts every worktree session under `other`. A transcript counts to the registered
  project whose directory holds its session's `cwd`, worktrees included.
- `029f48fe` (factory): `seldon verify`'s protected-paths check never runs in a project with a coordination lane,
  because `load_dispatch_config` loaded into the caller's dict and a second load read its own `_re`.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as dispatch_cmd
from seldon.commands.cc import register_task_file
from seldon.core import dispatch as D
from seldon.core import returns as RT
from tests.dispatch_scaffold import git, make_project
from tests.test_dispatch_stuck_and_journal import (  # noqa: F401  (fixtures)
    NEO4J_DB, _events, _notifications, _register, _run, domain_config, project)
from tests.test_sel008_cross_project_waits_and_block_reason import OTHER_DB, other_db  # noqa: F401  (fixture)
from tests.test_sel013r_answers_files_its_return import _config, _invoke, _repo, _today
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import (
    FILING, RESULT, _numbered_consumer_task, _prop, _write)
from tests.test_sel052_held_alarm import _block
from tests.test_sel054_launch_path import LANE
from tests.testdb import TEST_DATABASE

ROOT = Path(__file__).resolve().parents[1]
neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


# ============================================================================ 029f48fe: one parsed config, loaded twice

def test_loading_one_parsed_config_twice_reads_the_same_block(tmp_path):
    """factory's reproduction: `load_dispatch_config` then `check_protected_paths` on the same parsed config."""
    from seldon.commands.verify import check_protected_paths
    from seldon.config import load_project_config
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": LANE, "protected_paths": ["cc_tasks/**"]})
    (p / "cc_tasks" / "t.md").write_text("# t\n")
    git(p, "add", "-A")
    git(p, "commit", "-qm", "t")
    cfg = load_project_config(p)
    before = json.dumps(cfg, sort_keys=True, default=str)
    first = D.load_dispatch_config(p, cfg)
    assert json.dumps(cfg, sort_keys=True, default=str) == before, "the loader left the caller's dict as written"
    second = D.load_dispatch_config(p, cfg)
    assert first["coordination_lane"]["name_pattern"] == second["coordination_lane"]["name_pattern"]
    r = check_protected_paths(p, cfg)
    assert r.symbol == "pass", r.summary


def test_seldon_verify_runs_the_protected_paths_check_after_the_gate_check_in_a_lane_project(tmp_path):
    """The order `seldon verify` runs them in: the gate check loads the block first."""
    from seldon.commands.verify import check_gate, check_protected_paths
    from seldon.config import load_project_config
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": LANE, "protected_paths": ["bank/grants/**"]})
    cfg = load_project_config(p)
    check_gate(p, cfg)
    r = check_protected_paths(p, cfg)
    assert not r.summary.startswith("not checked"), r.summary
    assert r.details == ["bank/grants/** matches no tracked path"]


# ============================================================================ b5456536: the held ring's owner

def test_the_merge_remedy_matches_the_reason_the_dispatcher_writes():
    reason = dispatch_cmd.block_reason("merge_blocked", 0, "logs/dispatch/x.log")
    assert reason.startswith(D.BLOCK_REASON_PREFIX)
    assert "merge_blocked Issue" in D.held_remedy("abcdef1234", reason)
    assert "regate abcdef12" in D.held_remedy("abcdef1234", dispatch_cmd.block_reason("stop_gate_unpassed", 0, "l"))


def _with_lane(project):
    body = yaml.safe_load((project / "seldon.yaml").read_text(encoding="utf-8"))
    body["dispatch"]["coordination_lane"] = LANE
    (project / "seldon.yaml").write_text(yaml.safe_dump(body), encoding="utf-8")
    subprocess.run(["git", "commit", "-q", "-am", "lane"], cwd=project, check=True, capture_output=True)


@pytest.mark.usefixtures("clean_test_db")
def test_a_held_lane_task_is_recorded_for_the_coordinator_and_never_rings_the_operator(project, neo4j_driver,
                                                                                       domain_config, monkeypatch):
    """factory OODA-030 (000702ad): a coordinator check-in, held `merge_blocked` (`lane_wrote_outside`), rang the
    operator's notifier twice. A person's held task beside it still rings."""
    _with_lane(project)
    lane_tid = _register(project, neo4j_driver, domain_config, rel="cc_tasks/OODA-030_check_in.md")
    person_tid = _register(project, neo4j_driver, domain_config, rel="cc_tasks/FAC-87_build.md")
    reason = dispatch_cmd.block_reason("merge_blocked", 0, "logs/dispatch/x.log")
    for tid in (lane_tid, person_tid):
        _block(project, neo4j_driver, domain_config, tid, reason)
    stamps = [e["timestamp"] for e in _events(project, "artifact_state_changed")
              if e["payload"].get("to_state") == "blocked"]
    start = max(datetime.fromisoformat(s.replace("Z", "+00:00")) for s in stamps)
    monkeypatch.setattr(dispatch_cmd, "_utcnow", lambda: start + timedelta(minutes=20))
    out = _run(project, ["once"])
    assert out.exit_code == 0, out.output
    held = {e["payload"]["task_id"]: e["payload"] for e in _events(project, D.EVENT_HELD)}
    assert held[lane_tid]["owner"] == D.HELD_OWNER_COORDINATOR
    assert held[person_tid]["owner"] == D.HELD_OWNER_PERSON
    assert "merge_blocked Issue" in held[lane_tid]["remedy"], "the merge-specific remedy, not the generic one"
    rang = [n for n in _notifications(project) if n.startswith("held")]
    assert len(rang) == 1, f"only the person's task rings the operator's notifier: {_notifications(project)}"
    assert "the coordinator's, not notified" in out.output


# ============================================================================ 4d672464: worktree sessions by cwd

def _collector():
    spec = importlib.util.spec_from_file_location("observability_collect_sel074",
                                                  ROOT / "scripts" / "observability_collect.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _line(msg_id, ts, cwd=None, output=100):
    rec = {"type": "assistant", "timestamp": ts, "message": {"id": msg_id, "usage": {"output_tokens": output}}}
    if cwd:
        rec["cwd"] = cwd
    return json.dumps(rec)


def test_a_worktree_session_counts_to_its_project_not_to_other(tmp_path, monkeypatch):
    oc = _collector()
    root = tmp_path / "projects"
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    # A dispatched session: Claude Code encodes `/x/proj/.claude/worktrees/calm-fox` with every `/` and `.` as `-`.
    wt = root / "-x-proj--claude-worktrees-calm-fox"
    wt.mkdir(parents=True)
    (wt / "a.jsonl").write_text(_line("m1", now, cwd="/x/proj/.claude/worktrees/calm-fox") + "\n")
    # The same shape with no `cwd` on any line: read from the directory's name.
    bare = root / "-x-proj--claude-worktrees-other-name"
    bare.mkdir()
    (bare / "b.jsonl").write_text(_line("m2", now) + "\n")
    # A nested project's session goes to the deepest registered directory that holds it.
    nested = root / "-x-proj-sub"
    nested.mkdir()
    (nested / "c.jsonl").write_text(_line("m3", now, cwd="/x/proj/sub") + "\n")
    # A directory no registered project holds stays `other`.
    stray = root / "-y-elsewhere"
    stray.mkdir()
    (stray / "d.jsonl").write_text(_line("m4", now, cwd="/y/elsewhere") + "\n")
    monkeypatch.setattr(oc, "CLAUDE_PROJECTS_ROOT", root)
    conn = oc.init_db(tmp_path / "metrics.db")
    oc.collect_tokens(conn, now, [{"project_dir": Path("/x/proj"), "slug": "proj"},
                                  {"project_dir": Path("/x/proj/sub"), "slug": "sub"}])
    conn.commit()
    got = {scope: v for scope, v in conn.execute(
        "SELECT scope, metric_value FROM metrics WHERE metric_name = 'tokens.output.weekly'").fetchall()}
    assert got["proj"] == 200, got
    assert got["sub"] == 100, got
    assert got["other"] == 100, got
    assert got["aggregate"] == 400, got


def test_the_claude_directory_key_encodes_every_non_alphanumeric_character():
    oc = _collector()
    assert oc.claude_dir_key(Path("/Users/b/GitHub/seldon/.claude/worktrees/x_y")) == \
        "-Users-b-GitHub-seldon--claude-worktrees-x-y"


# ============================================================================ d1a92cfa: one return answers two filings

@pytest.mark.parametrize("value, refs", [
    ("producer:F-1, producer:F-2", [("producer", "F-1"), ("producer", "F-2")]),
    ("`producer:F-1`, `producer:F-2`.", [("producer", "F-1"), ("producer", "F-2")]),
    ("producer:F-1, producer:F-1", [("producer", "F-1")]),
])
def test_the_answers_header_takes_a_list(value, refs):
    parsed = D.parse_answers(value)
    assert parsed["kind"] == "ref" and parsed["refs"] == refs and (parsed["project"], parsed["ref"]) == refs[0]


@pytest.mark.parametrize("bad", ["producer:F-1, F-2", "producer:F-1,", ", producer:F-1"])
def test_a_list_with_an_unqualified_item_is_refused(bad):
    parsed = D.parse_answers(bad)
    assert parsed["kind"] is None and "<repo>:<ref>" in parsed["error"]


@pytest.fixture
def pair(tmp_path, monkeypatch, other_db, clean_test_db):
    producer = _repo(tmp_path / "producer", "producer", TEST_DATABASE)
    consumer = _repo(tmp_path / "consumer", "consumer", other_db, origin=True)
    monkeypatch.chdir(producer)
    return producer, consumer


def _filing(producer, driver, dc, stem, filed_by="consumer"):
    rel = f"cc_tasks/{stem}.md"
    return register_task_file(project_dir=producer, config=_config(producer), driver=driver, database=TEST_DATABASE,
                              domain_config=dc, session_id=None, actor="desktop", allow_untracked=True,
                              task_path=_write(producer, rel, FILING.replace("**Filed by:** consumer",
                                                                             f"**Filed by:** {filed_by}"))
                              )["artifact_id"]


def _answering(producer, driver, dc, answers: str):
    rel = "cc_tasks/2026-11-29_SEL-905_answer_two_filings.md"
    task = ("# SEL-905: answer two filings\n\n**Spend:** zero.\n**Network:** none.\n**After:** none\n"
            + (f"**Answers:** {answers}\n" if answers else "") + "\n## 1. x\n")
    out = register_task_file(project_dir=producer, config=_config(producer), driver=driver, database=TEST_DATABASE,
                             domain_config=dc, session_id=None, task_path=_write(producer, rel, task), actor="cc",
                             allow_untracked=True)
    _write(producer, "cc_tasks/2026-11-29_SEL-905_answer_two_filings_RESULT.md", RESULT)
    return rel, out["artifact_id"]


def _returns_in(consumer: Path) -> list:
    return sorted(p.name for p in (consumer / "cc_tasks").glob(f"{_today()}_SQ-*.md"))


@neo4j_tests
def test_a_second_filing_named_after_the_return_is_closed_by_that_return(pair, neo4j_driver, domain_config):
    """hazbrief-mcp HB-249's shape (ADDENDUM 01): the header names one filing, the return closed it, and the second
    run, `--answers <the other filing>`, was refused `answers_unresolved`. Now it closes the other filing by the one
    return already filed, and writes no second return."""
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    one = _filing(producer, neo4j_driver, domain_config, "2026-11-28_consumer_filing_one")
    two = _filing(producer, neo4j_driver, domain_config, "2026-11-28_consumer_filing_two")
    rel, _tid = _answering(producer, neo4j_driver, domain_config, "producer:2026-11-28_consumer_filing_one")
    first = _invoke("return", rel)
    assert first.exit_code == 0, first.output
    assert _prop(neo4j_driver, one, "state", TEST_DATABASE) == "completed"
    assert _prop(neo4j_driver, two, "state", TEST_DATABASE) == "proposed"
    written = _returns_in(consumer)
    assert len(written) == 1

    second = _invoke("return", rel, "--answers", "producer:2026-11-28_consumer_filing_two")
    assert second.exit_code == 0, second.output
    assert "already filed" in second.output and f"filing {two[:8]} closed by its return" in second.output
    # A filing an earlier run closed is reported as closed, not walked "completed -> completed" (seen on aacps AP-10).
    assert f"filing {one[:8]} was already closed" in second.output, second.output
    assert _prop(neo4j_driver, two, "state", TEST_DATABASE) == "completed"
    assert _returns_in(consumer) == written, "no second return"


@neo4j_tests
def test_a_header_naming_two_filings_files_one_return_that_closes_both(pair, neo4j_driver, domain_config):
    """aacps-ai-policy AP-10's shape (d1a92cfa): FAC-85 asked for "one `seldon cc return` for both filings"."""
    producer, consumer = pair
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    one = _filing(producer, neo4j_driver, domain_config, "2026-11-28_consumer_filing_one")
    two = _filing(producer, neo4j_driver, domain_config, "2026-11-28_consumer_filing_two")
    rel, tid = _answering(producer, neo4j_driver, domain_config,
                          "producer:2026-11-28_consumer_filing_one, producer:2026-11-28_consumer_filing_two")
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{one}, producer:{two}"
    filed = _invoke("return", rel)
    assert filed.exit_code == 0, filed.output
    assert [_prop(neo4j_driver, f, "state", TEST_DATABASE) for f in (one, two)] == ["completed", "completed"]
    (ret,) = _returns_in(consumer)
    text = (consumer / "cc_tasks" / ret).read_text(encoding="utf-8")
    assert one[:8] in text and two[:8] in text, "the return names both filings it answers"


@neo4j_tests
def test_filings_with_two_consumers_are_refused_before_anything_is_written(pair, neo4j_driver, domain_config,
                                                                          tmp_path):
    producer, consumer = pair
    _repo(tmp_path / "elsewhere", "elsewhere", OTHER_DB)
    _filing(producer, neo4j_driver, domain_config, "2026-11-28_consumer_filing_one")
    _filing(producer, neo4j_driver, domain_config, "2026-11-28_elsewhere_filing", filed_by="elsewhere")
    text = "**Answers:** producer:2026-11-28_consumer_filing_one, producer:2026-11-28_elsewhere_filing\n"
    with pytest.raises(ValueError, match="share one consumer"):
        RT.resolve_all(text, producer, _config(producer))
