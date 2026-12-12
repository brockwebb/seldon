"""SEL-178R Part B (AD-036 ADDENDUM 26, R48 to R50): the record reaches a coordinator at its start and at the turn of
need, and the internal search reaches results as a tier of its own.

Every corpus is a scratch git repository; nothing reads the operator's repositories, and no model is loaded: the
served arm (the only part of recall that loads an encoder) is replaced by a guard that fails the test if it is asked
to run.

- R48: a RESULT, an after-action report and an evidence file are found by the record tier, printed under their own
  heading; the design tier's hits are byte-identical with and without the key; a record-tier receipt names its tier
  and `verify` re-runs that tier at the receipt's commit.
- R49: `seldon go [--brief] <handoff>` prints at most `recall.top_n` one-line hits with ids, before anything else.
- R50: `seldon recall --query "<text>"` prints at most `recall.top_n` one-line hits with ids.
- With `prior_art.internal.record_include` absent there is no record tier and the search's output is today's.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.core import prior_art as pa
from seldon.core import recall as R

RECORD = ["cc_tasks/**", "docs/after_action/**", "docs/evidence/**"]
TOP_N = 3

FILES = {
    "README.md": "x\n",
    "docs/design/AD-001_unit.md": "# AD-001 the unit\n\nThe unit of extraction is the paragraph.\n\n"
                                  "Kept worktrees hold disk space until they are swept.\n",
    "cc_tasks/2026-12-06_TST-089_count_the_merges.md": "# TST-089: count the merges\n\nCount them.\n",
    "cc_tasks/2026-12-06_TST-089_count_the_merges_RESULT.md":
        "# RESULT: TST-089, of 40 merges 31 changed nothing any test read\n\n"
        "Of 40 merges, 31 changed nothing any test read.\n",
    "cc_tasks/2026-12-05_TST-158_spend_RESULT.md":
        "# RESULT: TST-158, a session that passes its spend estimate is not stopped\n\n"
        "A session that passes its spend estimate is recorded and looked at, and is not stopped.\n",
    "docs/after_action/2026-12-01_where_the_disk_went.md":
        "# After action: where the disk went\n\nThe disk space went to kept worktrees, 41 GB.\n",
    "docs/evidence/tst145/table.md": "| tree | GB |\n\nTST-145's evidence table: worktrees held the quarantine "
                                     "sample.\n",
    "handoffs/2026-12-07_FCT-1_the_merges_were_counted_and_tst_200_is_open.md":
        "# FCT-1: the merges were counted, and TST-200 is open\n\n"
        "Open: TST-200 waits on TST-145's table. TST-089 is merged.\n",
    "cc_tasks/2026-12-07_TST-200_the_next_thing.md": "# TST-200: the next thing\n\nTo do.\n",
    "cc_tasks/2026-12-07_TST-200_the_next_thing_RESULT.md":
        "# RESULT: TST-200, the next thing was done\n\nDone.\n",
}


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def _config(project: Path, record: bool) -> dict:
    internal = {"default_include": ["docs/design/**", "handoffs/**"], "suffixes": [".md"], "top_n": 20,
                "max_file_bytes": 100000, "bm25": {"k1": 1.2, "b": 0.75}}
    if record:
        internal["record_include"] = list(RECORD)
    return {
        "project": {"name": "proj"},
        "prior_art": {
            "log": "state/q.jsonl",
            "internal_roots": [{"name": "proj", "path": str(project)}],
            "internal": internal,
            "library": {"graph": str(project / "nolib"), "k": 20},
            "gate": {"design_dir": "docs/design", "baseline": "docs/design/AD-036_baseline.txt",
                     "exempt_globs": ["*_ADDENDUM_*.md"],
                     "verdict_ledger_without_governed": "state/verdicts.jsonl"},
        },
        "recall": {"top_n": TOP_N, "min_shared_terms": 2, "max_file_bytes": 100000, "headline_chars": 120,
                   "result_globs": ["cc_tasks/*_RESULT*.md"], "failure_terms": ["fail"],
                   "bm25": {"k1": 1.2, "b": 0.75},
                   # Enabled, and naming a graph: only `use_served=False` keeps the encoder unloaded.
                   "served": {"enabled": True, "k": 20, "rrf_k": 60, "graphs": {"proj": "governed"}}},
    }


def _write_config(project: Path, config: dict) -> None:
    (project / "seldon.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    _git(project, "add", "seldon.yaml")
    _git(project, "commit", "-q", "--no-verify", "-m", "config")


@pytest.fixture
def proj(tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    _git(project, "init", "-q")
    _git(project, "config", "user.email", "t@t")
    _git(project, "config", "user.name", "t")
    _git(project, "config", "core.hooksPath", "/dev/null")
    for rel, text in FILES.items():
        p = project / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    (project / "docs/design/AD-036_baseline.txt").write_text("")
    (project / "state").mkdir()
    (project / "state/q.jsonl").write_text("")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "--no-verify", "-m", "init")
    _write_config(project, _config(project, record=True))

    def no_served(query, repos, cands, s, notes):
        # The served arm loads a dense encoder; R49 and R50 must not ask it to run (no model call).
        assert not s.served_enabled, "the served arm was enabled for a start line or a recall query"
        return []

    monkeypatch.setattr(R, "served", no_served)
    return project


def _without_record(project: Path) -> None:
    _write_config(project, _config(project, record=False))


def _settings(project: Path) -> pa.Settings:
    return pa.settings(project, yaml.safe_load((project / "seldon.yaml").read_text()))


def _cli(args: list, cwd: Path):
    from seldon.cli import main
    runner = CliRunner()
    import os
    old = os.getcwd()
    os.chdir(cwd)
    try:
        return runner.invoke(main, args, catch_exceptions=False)
    finally:
        os.chdir(old)


# ============================================================================================ R48: the record tier

def test_record_include_absent_means_no_record_tier(proj):
    _without_record(proj)
    s = _settings(proj)
    assert s.record_include is None and s.record_roots == ()
    with pytest.raises(pa.PriorArtError, match="record_include"):
        pa.Internal(s, pa.TIER_RECORD)


def test_record_include_malformed_is_named(proj):
    config = _config(proj, record=True)
    config["prior_art"]["internal"]["record_include"] = []
    with pytest.raises(pa.PriorArtError, match="record_include"):
        pa.settings(proj, config)


@pytest.mark.parametrize("query,path", [
    ("changed nothing any test read", "cc_tasks/2026-12-06_TST-089_count_the_merges_RESULT.md"),
    ("disk space went", "docs/after_action/2026-12-01_where_the_disk_went.md"),
    ("worktrees held quarantine", "docs/evidence/tst145/table.md"),
])
def test_record_tier_finds_a_result_an_after_action_report_and_evidence(proj, query, path):
    s = _settings(proj)
    design = pa.Internal(s).search(query)
    assert path not in {h.path for h in design["hits"]}, "the design tier must not reach it (its include is today's)"
    record = pa.Internal(s, pa.TIER_RECORD).search(query)
    assert record["hits"] and record["hits"][0].path == path


def test_design_tier_is_byte_identical_and_the_record_tier_prints_under_its_own_heading(proj):
    query = "disk space"
    with_key = _cli(["prior-art", "search", "--internal", query, "--project", str(proj)], proj)
    assert with_key.exit_code == 0, with_key.output
    _without_record(proj)
    without_key = _cli(["prior-art", "search", "--internal", query, "--project", str(proj)], proj)
    assert without_key.exit_code == 0, without_key.output
    # The first line carries the seconds taken; everything after it, up to the record tier's heading, is the design
    # tier's print-out and its receipts, and the commit of the config moved HEAD, so the repo identity is compared
    # by shape.
    def design_part(text: str) -> list:
        body = text.split("\nRecord tier", 1)[0].splitlines()[1:]
        # SEL-231: the saved receipts' id is their content address, so it moves with the commit the receipts name.
        return [re.sub(r"saved receipt: [0-9a-f]{16}", "saved receipt: <id>",
                       re.sub(r"proj@[0-9a-f]{12,40}", "proj@<head>", ln)) for ln in body]
    assert design_part(with_key.output) == design_part(without_key.output)
    assert "Record tier" not in without_key.output
    head = with_key.output.index("\nRecord tier")
    assert with_key.output.index("\nReceipts:") < head
    rec = with_key.output[head:]
    assert "docs/after_action/2026-12-01_where_the_disk_went.md" in rec
    assert re.search(r'- internal receipt: query "disk space" \| tier record \| repo proj@[0-9a-f]{40} \| hits ', rec)


def test_run_search_adds_record_only_with_the_key(proj):
    from seldon.commands.prior_art import run_search
    with_key = run_search("internal", "disk space", project_dir=proj)
    assert with_key["record"]["tier"] == "record"
    assert with_key["record"]["total_hits"] >= 1
    _without_record(proj)
    without_key = run_search("internal", "disk space", project_dir=proj)
    assert "record" not in without_key
    for k in ("receipts", "top", "total_hits"):
        a = json.loads(re.sub(r"proj@[0-9a-f]{40}", "proj@<head>", json.dumps(with_key[k])))
        b = json.loads(re.sub(r"proj@[0-9a-f]{40}", "proj@<head>", json.dumps(without_key[k])))
        assert a == b, k


def _note(project: Path, internal_receipt: str) -> Path:
    body = ("# AD-099 a note\n\n## 2. Prior art\n\n### External\n\n"
            f'- library receipt: query "unit" | release lib.json sha256:{"a" * 64} | rows none\n\n'
            f"### Internal\n\n{internal_receipt}\n\n## 3. Decisions\n")
    p = project / "docs/design/AD-099_note.md"
    p.write_text(body)
    return p


class _Lib:
    def search(self, query, k=None):
        return {"query": query, "release": "lib.json", "sha256": "a" * 64, "rows": [], "hits": []}

    def search_release(self, *a, **k):
        raise pa.PriorArtError("unavailable")

    def resolve_superseded(self, rows, exclude_sha256=None):
        return {"missing": [], "served": None, "unchecked": []}


def test_a_record_tier_receipt_names_its_tier_and_verify_reruns_that_tier(proj):
    s = _settings(proj)
    tool = pa.Internal(s, pa.TIER_RECORD)
    receipt = tool.receipts(tool.search("disk space went"))[0]
    assert "| tier record | repo proj@" in receipt
    note = _note(proj, receipt)
    v = pa.verify_note(note, s, library=_Lib())
    internal = [r for r in v.receipts if r.kind == "internal"]
    assert internal[0].tier == "record" and internal[0].status == pa.PASS, (v.problems, internal[0].detail)
    # The same hit claimed for the design tier is not returned there: verify re-ran the tier the receipt names.
    note.write_text(note.read_text().replace("| tier record ", ""))
    v = pa.verify_note(note, s, library=_Lib())
    internal = [r for r in v.receipts if r.kind == "internal"]
    assert internal[0].tier is None and internal[0].status == pa.ID_NOT_RETURNED


def test_a_record_tier_receipt_without_the_key_is_malformed(proj):
    s = _settings(proj)
    tool = pa.Internal(s, pa.TIER_RECORD)
    note = _note(proj, tool.receipts(tool.search("disk space went"))[0])
    _without_record(proj)
    v = pa.verify_note(note, _settings(proj), library=_Lib())
    internal = [r for r in v.receipts if r.kind == "internal"]
    assert internal[0].status == pa.MALFORMED and "record_include" in internal[0].detail


def test_a_receipt_written_before_r48_parses_as_before(proj):
    s = _settings(proj)
    tool = pa.Internal(s)
    receipt = tool.receipts(tool.search("unit of extraction"))[0]
    assert "tier" not in receipt
    v = pa.verify_note(_note(proj, receipt), s, library=_Lib())
    internal = [r for r in v.receipts if r.kind == "internal"]
    assert internal[0].tier is None and internal[0].status == pa.PASS


# ========================================================================================= R50: the turn of need

def _hit_lines(text: str) -> list:
    return [ln for ln in text.splitlines() if ln.startswith("  - ")]


def test_recall_query_prints_at_most_top_n_lines_with_ids_and_the_answer_first(proj):
    out = _cli(["recall", "--query", "merges changed nothing any test read", "--project", str(proj)], proj)
    assert out.exit_code == 0, out.output
    lines = _hit_lines(out.output)
    assert 1 <= len(lines) <= TOP_N
    assert "proj:cc_tasks/2026-12-06_TST-089_count_the_merges_RESULT.md:" in lines[0]
    assert "no model call" in out.output


def test_recall_query_without_the_record_tier_still_answers_from_recall001(proj):
    _without_record(proj)
    out = _cli(["recall", "--query", "session passes spend estimate stopped", "--project", str(proj)], proj)
    assert out.exit_code == 0, out.output
    lines = _hit_lines(out.output)
    assert 1 <= len(lines) <= TOP_N
    assert any("proj:2026-12-05_TST-158_spend_RESULT" in ln for ln in lines)
    assert "no record tier" in out.output


def test_recall_query_logs_one_line_and_commits_it(proj):
    out = _cli(["recall", "--query", "disk space went", "--project", str(proj)], proj)
    assert out.exit_code == 0, out.output
    rows = [json.loads(x) for x in (proj / "state/q.jsonl").read_text().splitlines() if x.strip()]
    mine = [r for r in rows if r.get("purpose") == "recall_query"]
    assert len(mine) == 1 and mine[0]["printed"] and mine[0]["record_tier"] is True
    assert _git(proj, "status", "--porcelain", "--", "state/q.jsonl") == ""


def test_recall_without_a_recall_block_is_refused_by_name(proj):
    config = _config(proj, record=True)
    del config["recall"]
    _write_config(proj, config)
    out = _cli(["recall", "--query", "disk space", "--project", str(proj)], proj)
    assert out.exit_code != 0 and "recall:" in out.output


# ============================================================================================= R49: the start line

HANDOFF = "handoffs/2026-12-07_FCT-1_the_merges_were_counted_and_tst_200_is_open.md"


def test_go_with_a_handoff_prints_the_records_first(proj, monkeypatch):
    from seldon.commands import go
    monkeypatch.setenv("CLAUDECODE", "1")
    text = go.assemble_go_context(project_dir=str(proj), brief=True, handoff_path=str(proj / HANDOFF))
    first = text.split("\n\n---\n\n", 1)[0]
    assert first.startswith("## Recall for this handoff (AD-036-R49)")
    lines = _hit_lines(first)
    assert 1 <= len(lines) <= TOP_N
    assert all(re.match(r"  - \S+  \S+:\S+", ln) for ln in lines), lines
    # The handoff names TST-089 and TST-200; their RESULTs are records that bear on it.
    assert any("TST-089" in ln for ln in lines) and any("TST-200" in ln for ln in lines), lines
    assert "no model call" in first


def test_go_section_reaches_an_id_recall001_did_not_cover_through_the_record_tier(proj):
    from seldon.commands import go
    from seldon.core import record_recall as RR
    config = yaml.safe_load((proj / "seldon.yaml").read_text())
    found = RR.for_handoff(proj, config, proj / HANDOFF)
    # TST-145 has no RESULT, so RECALL-001 holds no candidate for it; the record tier finds its evidence file.
    rows = [ln.__dict__ for ln in found.lines]
    assert len(found.lines) <= TOP_N, rows
    assert any(ln.path == "docs/evidence/tst145/table.md" and ln.source == RR.SOURCE_RECORD
               for ln in found.lines), rows
    assert go._get_handoff_recall_section(str(proj), None) is None


def test_go_start_logs_one_line_and_commits_it(proj):
    from seldon.commands import go
    go._get_handoff_recall_section(str(proj), str(proj / HANDOFF))
    rows = [json.loads(x) for x in (proj / "state/q.jsonl").read_text().splitlines() if x.strip()]
    mine = [r for r in rows if r.get("purpose") == "coordinator_start"]
    assert len(mine) == 1 and mine[0]["handoff"] == Path(HANDOFF).name and mine[0]["printed"]
    assert _git(proj, "status", "--porcelain", "--", "state/q.jsonl") == ""


def test_go_without_a_recall_block_prints_what_it_did_before(proj):
    from seldon.commands import go
    config = _config(proj, record=True)
    del config["recall"]
    _write_config(proj, config)
    assert go._get_handoff_recall_section(str(proj), str(proj / HANDOFF)) is None


def test_go_json_carries_the_section(proj, monkeypatch):
    from seldon.commands import go
    monkeypatch.setenv("CLAUDECODE", "1")
    data = go.assemble_go_context_as_dict(project_dir=str(proj), brief=True, handoff_path=str(proj / HANDOFF))
    assert data["handoff_recall"].startswith("## Recall for this handoff")


def test_an_id_is_matched_as_a_whole_token():
    from seldon.core import record_recall as RR
    assert RR._mentions("SEL-158", "cc_tasks/2026-12-06_SEL-158_x_RESULT.md")
    assert not RR._mentions("SEL-15", "cc_tasks/2026-12-06_SEL-158_x_RESULT.md")
    assert not RR._mentions("AD-036", "seldon:AD-036-R48")
    assert RR._names("SEL-178", "docs/evidence/sel178/h1_questions.yaml")
    assert not RR._names("SEL-17", "docs/evidence/sel178/h1_questions.yaml")
