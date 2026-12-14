"""SEL-253 (filing 8e66065e, AD-021 ADDENDUM 01): every listing in `seldon go` has a bound read from config and,
past it, one line `N more: <the command that prints them all>`; a brief names the command reference instead of
printing it. No Neo4j: the listings are driven from the event log and from briefing data given directly."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.cli import main
from seldon.commands import go as G

MORE = " more: `seldon go --listing "


def _project(tmp_path: Path, bounds: dict | None = None, **go_block) -> Path:
    doc = {
        "event_store": {"path": "seldon_events.jsonl"},
        "neo4j": {"database": "t", "uri": "bolt://localhost:1"},
        "project": {"domain": "research", "name": "t", "slug": "t"},
        "dispatch": {"enabled": False, "branch": "main",
                     "standing_band_ref": "controls.yaml#spend.daily_tokens",
                     "poll_interval_s": 300, "permission_mode": "bypassPermissions",
                     "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
                     "lease_file": ".seldon/dispatch.lock"},
    }
    if bounds is not None or go_block:
        doc["go"] = {**({"listing_bounds": bounds} if bounds is not None else {}), **go_block}
    (tmp_path / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    (tmp_path / "controls.yaml").write_text(yaml.safe_dump({"spend": {"daily_tokens": 1}}), encoding="utf-8")
    (tmp_path / "cc_tasks").mkdir(exist_ok=True)
    return tmp_path


def _event(root: Path, event_type: str, payload: dict) -> None:
    line = {"event_id": str(uuid.uuid4()), "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "session_id": "s", "actor": "dispatcher", "authority": "accepted", "payload": payload}
    with open(root / "seldon_events.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")


def _finish(root: Path, n: int, *, failed: frozenset = frozenset()) -> list[str]:
    ids = [f"{i:08d}-task" for i in range(n)]
    for i, tid in enumerate(ids):
        ok = i not in failed
        _event(root, "dispatch_launched", {"task_id": tid})
        _event(root, "dispatch_finished", {"task_id": tid, "exit_code": 0 if ok else 2, "ok": ok,
                                           "result_present": ok, "graph_state_observed": "completed",
                                           "log_path": f"logs/dispatch/{i}.log"})
    return ids


def _dispatch_rows(text: str) -> list[str]:
    block = text.split("**Last dispatch per task:**", 1)[1].split("\n\n", 1)[0]
    return [ln for ln in block.splitlines() if ln.startswith("- `")]


def _more_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if MORE in ln]


# --- the dispatcher's listing, from the event log ----------------------------------------------------------------

def test_a_listing_past_its_bound_prints_the_bound_and_one_more_line(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 3})
    _finish(root, 7)
    out = G._get_dispatch_section(str(root), G.listing_bounds(str(root)))
    assert len(_dispatch_rows(out)) == 3
    more = _more_lines(out)
    assert len(more) == 1 and more[0].startswith("- 4 more: `seldon go --listing last_dispatch`")


def test_the_command_the_more_line_names_exists_and_prints_every_row(tmp_path, monkeypatch):
    root = _project(tmp_path, {"last_dispatch": 3})
    ids = _finish(root, 7)
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, ["go", "--listing", "last_dispatch"])
    assert result.exit_code == 0, result.output
    assert all(f"`{tid[:8]}`" in result.output for tid in ids)
    assert MORE not in result.output


def test_a_listing_under_its_bound_prints_every_row_and_no_more_line(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 10})
    _finish(root, 4)
    out = G._get_dispatch_section(str(root), G.listing_bounds(str(root)))
    assert len(_dispatch_rows(out)) == 4
    assert _more_lines(out) == []


def test_the_bound_comes_from_config(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 2})
    _finish(root, 6)
    assert len(_dispatch_rows(G._get_dispatch_section(str(root), G.listing_bounds(str(root))))) == 2
    _project(tmp_path, {"last_dispatch": 5})
    assert len(_dispatch_rows(G._get_dispatch_section(str(root), G.listing_bounds(str(root))))) == 5


def test_a_failed_dispatch_is_kept_before_a_completed_one_and_the_newest_first(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 2})
    ids = _finish(root, 6, failed=frozenset({0}))
    rows = _dispatch_rows(G._get_dispatch_section(str(root), G.listing_bounds(str(root))))
    assert f"`{ids[0][:8]}`" in rows[0]        # the failed one, though oldest
    assert f"`{ids[5][:8]}`" in rows[1]        # then the newest


def test_the_assembled_brief_applies_the_project_bound(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 2})
    _finish(root, 5)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert len(_dispatch_rows(text)) == 2
    assert any(ln.startswith("- 3 more: `seldon go --listing last_dispatch`") for ln in _more_lines(text))


# --- the project-state listings, from briefing data ---------------------------------------------------------------

def _briefing(n: int) -> dict:
    tasks = [f"{i:08d}-0000-0000-0000-000000000000" for i in range(2 * n)]
    states = {t: "proposed" for t in tasks}

    class _Chain:
        def __init__(self, a, b):
            self.nodes, self.pairs, self.is_simple_path = [a, b], [(a, b)], True
    return {
        "open_tasks": [{"description": f"task {i}", "state": "proposed"} for i in range(n)],
        "stale_artifacts": [{"artifact_id": f"stale{i:04d}", "value": i, "description": "d",
                             "_undecided_reason": "r"} for i in range(n)],
        "incomplete_provenance": [{"artifact_id": f"prov{i:05d}", "value": i, "description": "d"}
                                  for i in range(n)],
        "docs_health": {}, "graph_stats": {},
        "open_issues": [{"name": f"issue {i}", "state": "open", "importance": "high", "urgency": "high"}
                        for i in range(n)],
        "precedence": {
            "states": states, "descriptions": {}, "ready": tasks[:n],
            "chains": [_Chain(tasks[2 * i], tasks[2 * i + 1]) for i in range(n)],
            "external": {tasks[i]: [f"other:{i:08d}"] for i in range(n)},
            "external_states": {},
        },
    }


_STATE_KEYS = ("open_tasks", "next_ready", "chains", "waits_on_other_projects", "stale_artifacts",
               "incomplete_provenance", "open_issues")


def test_every_project_state_listing_past_its_bound_prints_one_more_line(tmp_path):
    root = _project(tmp_path, {k: 2 for k in _STATE_KEYS})
    out = G._format_project_state(_briefing(6), G.listing_bounds(str(root)))
    more = _more_lines(out)
    assert sorted(m.split("--listing ", 1)[1].split("`", 1)[0] for m in more) == sorted(_STATE_KEYS)
    assert all(m.startswith("- 4 more: ") for m in more)
    assert sum(1 for ln in out.splitlines() if ln.startswith("- ") and "prov0" in ln) == 2


def test_every_project_state_listing_under_its_bound_prints_every_row(tmp_path):
    root = _project(tmp_path, {k: 10 for k in _STATE_KEYS})
    out = G._format_project_state(_briefing(3), G.listing_bounds(str(root)))
    assert _more_lines(out) == []
    assert sum(1 for ln in out.splitlines() if ln.startswith("- ") and "prov0" in ln) == 3


def test_the_prior_art_backlog_listings_are_bounded(tmp_path, monkeypatch):
    from seldon.core import filing_look as FL
    from seldon.core import prior_art as pa
    root = _project(tmp_path, {"prior_art_notes": 2, "prior_art_unanswered": 2})
    notes = [{"family": f"docs/design/n{i}.md", "members": [f"docs/design/n{i}.md"], "recorded": False,
              "why": "w"} for i in range(5)]
    filed = [{"source_file": f"cc_tasks/t{i}.md", "task_id": f"{i:08d}x", "hits": 1} for i in range(5)]
    monkeypatch.setattr(pa, "unverified_notes", lambda root, config: notes)
    monkeypatch.setattr(FL, "unanswered", lambda root: filed)
    monkeypatch.setattr(G, "_open_task_ids", lambda project_dir, ids: set(ids))
    out = G._get_prior_art_backlog_section(str(root), G.listing_bounds(str(root)))
    assert sorted(m.split("--listing ", 1)[1].split("`", 1)[0] for m in _more_lines(out)) == [
        "prior_art_notes", "prior_art_unanswered"]


# --- the command reference ----------------------------------------------------------------------------------------

def test_a_brief_names_the_command_reference_instead_of_printing_it(tmp_path):
    root = _project(tmp_path)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "## Available Seldon Commands" not in text
    assert "`seldon go --listing commands`" in text


def test_the_command_reference_command_prints_it(tmp_path, monkeypatch):
    monkeypatch.chdir(_project(tmp_path))
    result = CliRunner().invoke(main, ["go", "--listing", "commands"])
    assert result.exit_code == 0, result.output
    assert "## Available Seldon Commands" in result.output and "`seldon go`" in result.output


def test_an_unknown_listing_is_refused_naming_the_known_ones(tmp_path, monkeypatch):
    monkeypatch.chdir(_project(tmp_path))
    result = CliRunner().invoke(main, ["go", "--listing", "nope"])
    assert result.exit_code != 0
    assert "last_dispatch" in result.output and "commands" in result.output


# --- config validation and the ceiling ----------------------------------------------------------------------------

def test_a_malformed_bound_is_said_in_the_brief_and_the_default_used(tmp_path):
    root = _project(tmp_path, {"last_dispatch": "many", "no_such_listing": 3})
    b = G.listing_bounds(str(root))
    assert b.caps["last_dispatch"] == G.DEFAULT_LISTING_BOUNDS["last_dispatch"]
    assert any("last_dispatch" in p for p in b.problems) and any("no_such_listing" in p for p in b.problems)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "go.listing_bounds" in text


def test_a_brief_above_the_configured_ceiling_says_so_and_names_its_largest_sections(tmp_path):
    root = _project(tmp_path, ceiling_chars=1000)
    (root / "handoffs").mkdir()
    (root / "handoffs" / "2026-12-14_h.md").write_text("x" * 5000, encoding="utf-8")
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    line = next(ln for ln in text.splitlines() if ln.startswith("**Brief size:**"))
    assert "go.ceiling_chars" in line and "Latest Handoff" in line
    _project(tmp_path, ceiling_chars=10_000_000)
    assert "**Brief size:**" not in G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)


def test_the_mcp_tool_says_what_brief_leaves_out_and_that_a_bound_applies():
    from seldon.mcp_server import RAW_TOOLS
    import inspect
    doc = inspect.getdoc(RAW_TOOLS["seldon_go"])
    assert "CLAUDE.md" in doc and "Available Seldon Commands" in doc and "bound" in doc and "listing" in doc
    assert "listing" in inspect.signature(RAW_TOOLS["seldon_go"]).parameters


@pytest.mark.parametrize("key", sorted(G.DEFAULT_LISTING_BOUNDS))
def test_seldon_declares_every_bound_in_its_own_config(key):
    cfg = yaml.safe_load((Path(__file__).resolve().parents[1] / "seldon.yaml").read_text())
    assert isinstance(cfg["go"]["listing_bounds"][key], int)
