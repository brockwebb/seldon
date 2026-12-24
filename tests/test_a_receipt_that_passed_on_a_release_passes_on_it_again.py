"""SEL-282 (AD-036 ADDENDUM 33): a prior-art receipt that passed on a named release passes on it again.

On a graph whose index is cut from the parse, squiddy's `search` keeps each document's best row and then fills its
places with its best rows whose block the SEGMENT RULE admits (DN-050 R-229). A graph that names no `block_kinds` takes
the installed kit's default, and squiddy SQ-240 (b60a3829, 2026-12-20) added `page` and `paragraph` to it. The index did
not change and the answer did: 54 of the 123 receipts seldon's notes hold on seldon-biblio stopped verifying.

The graph here is built by the kit's own calls, with one document in that shape. For `QUERY`, its blocks rank heading,
heading, paragraph, text, and a document has two places, so the three ways to search it give three answers:

    today's rule            the first heading and the `paragraph` block
    the rule before SQ-240  the first heading and the `text` block
    no fill at all          the two headings (what a rebuilt release answered before SEL-282)

Since squiddy SQ-260 a build records the rule it was made with and every search of that release uses it. `biblio` is a
release from before that, with the record taken out, as seldon-biblio's `076422bb` has none; `recorded` keeps it (SEL-292).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import yaml

from seldon.core import prior_art as pa
from tests.squiddy_premise import require
from tests.test_pa002_release_resolve import _ENCODER, _git, _stub_encoder
from tests.test_prior_art import _note, proj  # noqa: F401 (fixture)

DOC = "standard_a"
QUERY = "audit proof"
HEADING = "Audit proof"
PARAGRAPH = "The audit proof of a log is the list of nodes a client needs. " * 3
TEXT = "An audit proof lets a client check that a certificate was included in the log it names. " * 5
BLOCKS = (("text", HEADING), ("text", HEADING), ("paragraph", PARAGRAPH.strip()), ("text", TEXT.strip()))


def _parse(source_sha256: str) -> dict:
    blocks, off = [], 0
    for i, (kind, text) in enumerate(BLOCKS):
        blocks.append({"idx": i, "kind": kind, "level": None, "section_path": None, "text": text,
                       "char_span": [off, off + len(text)], "page": 1})
        off += len(text) + 2
    return {"doc_id": DOC, "parser": "stub", "plain_text": "\n\n".join(t for _k, t in BLOCKS), "blocks": blocks,
            "source_sha256": source_sha256}


def _forget_the_rule(graph, ix) -> None:
    """Make the served release one built before squiddy recorded the segment rule: its index manifest without the key."""
    path = Path(ix.work_dir(graph, ix.load_config(graph))) / ix.INDEX_MANIFEST
    man = json.loads(path.read_text(encoding="utf-8"))
    assert man.pop("segment_rule", None), "the installed squiddy records the rule (SQ-260)"
    path.write_text(json.dumps(man), encoding="utf-8")


def _parsed_graph(root: Path, segments: dict | None = None, recorded: bool = False):
    """A graph whose index is cut from the parse, with one release built, registered, committed and served; `recorded`
    keeps the segment rule the build recorded."""
    require("squiddy.index")
    from squiddy import index as ix
    from squiddy import init as ini
    from squiddy.config import load_graph
    spec = {"name": "sel282fixture", "title": "the SEL-282 fixture", "description": "SEL-282",
            "scope": {"topic": "one release searched under more than one segment rule"},
            "classes": [{"Work": "Node"}, {"AuthoredBy": "Edge"}],
            "emit": [{"metadata_document": {"fields": {"common": ["id", "kind", "title"]}, "citation_lines": False}}]}
    root.mkdir()
    config = yaml.safe_load(ini.render_config(spec, ini.sha256_text(yaml.safe_dump(spec)), "graph.yaml"))
    if segments:
        config.setdefault("domain", {}).setdefault("extract", {})["segments"] = segments
    (root / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    man_path = root / config["engine"]["paths"]["manifest"]
    man_path.parent.mkdir(parents=True, exist_ok=True)
    man_path.write_text(ini.render_manifest(spec, ini.render_config_data(spec)), encoding="utf-8")
    graph = load_graph(root)
    nodes, edges = ini.declared_classes(spec)
    graph.generated_json_schema.parent.mkdir(parents=True, exist_ok=True)
    graph.generated_json_schema.write_text(
        json.dumps({"$defs": {c: {"type": "object"} for c in [*nodes, *edges]}}), encoding="utf-8")

    source = root / "texts" / f"{DOC}.txt"
    source.parent.mkdir()
    source.write_text("the held file", encoding="utf-8")
    sha = ix.sha256_file(source)
    man = yaml.safe_load(man_path.read_text(encoding="utf-8"))
    man["documents"] = [{"id": DOC, "kind": "work", "stage": ix.in_graph_stage(graph), "title": "A standard",
                         "text_path": str(source), "text_sha256": sha, "local_path": str(source), "sha256": sha}]
    man_path.write_text(yaml.safe_dump(man, sort_keys=False), encoding="utf-8")
    parsed = graph.path("parsed_dir") / f"{DOC}.json"
    parsed.parent.mkdir(parents=True, exist_ok=True)
    parsed.write_text(json.dumps(_parse(sha)), encoding="utf-8")

    control = Path(ix.control_path(graph))
    control.parent.mkdir(parents=True, exist_ok=True)
    control.write_text(yaml.safe_dump({"index": {
        "work_dir": "work/index", "text_of_record": "parsed", "encoder": dict(_ENCODER),
        "encoder_pin": {"file": "pin.json", "sha256": "0" * 64},
        "dense": {"pad_to": "longest", "progress_rows": 2, "progress_seconds": 60, "pilot_rows": 2, "pilot_seed": 1,
                  "wall_seconds_max": 3600, "retries_per_unit": 1},
        "fusion": {"rrf_k": 60, "candidates_per_subarm": 200, "tuned": False},
        "top_k_documents": 3, "rows_per_document": 2, "text_max_chars": 1000, "corpus_progress_every": 50}}),
        encoding="utf-8")

    _git(root, "init", "-q")
    exports = Path(graph.path("exports_dir"))
    exports.mkdir(parents=True, exist_ok=True)
    data = json.dumps({"directed": True, "multigraph": True, "graph": {}, "nodes": [], "links": [], "edges": []})
    release = exports / "sel282_v1.json"
    release.write_text(data, encoding="utf-8")
    (exports / f"{graph.engine['export']['artifact_stem']}.json").write_text(data, encoding="utf-8")
    digest = hashlib.sha256(data.encode()).hexdigest()
    (exports / pa.EXPORT_REGISTER).write_text(
        "| version | file | date | sha256 | note |\n|---|---|---|---|---|\n"
        f"| **v1** | `{release.name}` | 2026-11-11 | `{digest[:16]}` | fixture |\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "release v1")
    ix.build(graph, encoder=_stub_encoder, release=release, repo=root, reader={"reader": "stub"})
    if not recorded:
        _forget_the_rule(graph, ix)
    return {"root": root, "release": release.name, "sha256": digest, "parsed": parsed}


def _library(proj, g) -> pa.Library:
    import numpy as np
    lib = pa.Library(pa.settings(proj["dir"], proj["config"]), g["root"], "biblio")
    #: Scores the stub's vectors by shortness, so the dense arm ranks the blocks heading, heading, paragraph, text.
    lib._qenc = lambda q: np.array([0.0, 0.0, 1.0, 0.0], dtype="float32")
    return lib


@pytest.fixture
def biblio(proj, tmp_path):
    g = _parsed_graph(tmp_path / "biblio")
    lib = _library(proj, g)
    yield {**g, "lib": lib, "s": lib.s}
    lib.close()


def _row(i: int) -> str:
    b = _parse("")["blocks"][i]
    return f"{DOC}#b{i}:{b['char_span'][0]}-{b['char_span'][1]}"


BEST, SECOND_HEADING, PARAGRAPH_ROW, TEXT_ROW = (_row(i) for i in range(4))


def _judged(proj, g, rows: list, lib=None):
    v = pa.verify_note(_note(proj, "AD-099_x.md", (
        "# AD-099 a note\n\n## Prior art\n\n### External\n\n"
        f'- graph receipt: query "{QUERY}" | release {g["release"]} sha256:{g["sha256"]} | rows {", ".join(rows)}\n\n'
        f'### Internal\n\n- internal receipt: query "unit of extraction" | repo sib@{proj["sha"]} '
        f"| hits docs/design/DN-001_unit.md:5\n")), (lib or g["lib"]).s, library=lib or g["lib"])
    return next(r for r in v.receipts if r.kind == "graph"), v


def _logged(s) -> list[dict]:
    return [x for x in map(json.loads, s.log.read_text().splitlines()) if x.get("arm") == "graphs"]


def test_the_fixture_is_in_the_shape_that_failed(biblio):
    """The premise: today's search leaves out the `text` block that the search before SQ-240 returned."""
    assert set(biblio["lib"].search(QUERY)["rows"]) == {BEST, PARAGRAPH_ROW}


def test_a_receipt_taken_under_todays_rule_passes(biblio, proj):
    r, v = _judged(proj, biblio, [BEST, PARAGRAPH_ROW])
    assert r.status == pa.PASS and v.verdict == "pass", v.problems
    assert all("segment_rule" not in x for x in _logged(biblio["s"])), "no other rule is tried when today's answers"


def test_a_receipt_taken_under_the_earlier_rule_passes_and_says_so(biblio, proj):
    r, v = _judged(proj, biblio, [BEST, TEXT_ROW])
    assert v.verdict == "pass", v.problems
    assert r.status == pa.EARLIER_RULE != pa.PASS
    assert "SQ-240" in r.detail and TEXT_ROW in r.detail, "the detail names the rule and what today's leaves out"


def test_the_search_under_the_earlier_rule_is_logged_with_its_rule(biblio, proj):
    _judged(proj, biblio, [BEST, TEXT_ROW])
    first, second = _logged(biblio["s"])
    assert "segment_rule" not in first
    assert "SQ-240" in second["segment_rule"] and second["sha256"] == biblio["sha256"]


@pytest.mark.parametrize("rows, why", [
    ([BEST, SECOND_HEADING], "a row in the release that no rule's search returned"),
    ([BEST, f"{DOC}#b9:1-2"], "a row the release does not hold"),
    ([PARAGRAPH_ROW, TEXT_ROW], "rows of two searches, which no one search returned together"),
])
def test_a_row_no_search_returned_still_fails(biblio, proj, rows, why):
    r, v = _judged(proj, biblio, rows)
    assert r.status == pa.ID_NOT_RETURNED, why
    assert "SQ-240" in r.detail, "the detail says the earlier rule was tried"
    assert v.verdict == "fail"


def test_trying_the_earlier_rule_leaves_the_served_search_as_it_was(biblio, proj):
    before = biblio["lib"].search(QUERY)["rows"]
    _judged(proj, biblio, [BEST, TEXT_ROW])
    assert biblio["lib"].search(QUERY)["rows"] == before


def test_a_graph_that_names_its_own_kinds_was_never_searched_another_way(proj, tmp_path):
    """The kit's default never decided this graph's answer, so no earlier default is tried."""
    g = _parsed_graph(tmp_path / "own", segments={"block_kinds": ["text", "paragraph"]})
    lib = _library(proj, g)
    r, _v = _judged(proj, g, [BEST, TEXT_ROW], lib)
    assert r.status == pa.ID_NOT_RETURNED and "SQ-240" not in r.detail


def test_a_kit_default_nobody_recorded_is_named_in_the_failure(biblio, proj, monkeypatch):
    """The next change of the kit's default says what changed, instead of failing old receipts without a reason."""
    from squiddy import extract
    monkeypatch.setattr(extract, "DEFAULT_BLOCK_KINDS", ("text", "table", "list", "page", "paragraph", "caption"))
    r, _v = _judged(proj, biblio, [BEST, SECOND_HEADING])
    assert r.status == pa.ID_NOT_RETURNED
    assert "caption" in r.detail and "KIT_BLOCK_KINDS" in r.detail


# ------------------------------------------------------------------ the same release, once a newer one is served

def test_a_rebuilt_release_answers_as_it_did_when_served(biblio):
    lib = biblio["lib"]
    again = lib.search_release(QUERY, biblio["release"], biblio["sha256"])
    assert again["index"] == "rebuilt"
    assert again["rows"] == lib.search(QUERY)["rows"]


@pytest.mark.parametrize("rows, status", [([BEST, PARAGRAPH_ROW], "pass"), ([BEST, TEXT_ROW], "earlier"),
                                          ([BEST, SECOND_HEADING], "id_not_returned")])
def test_a_receipt_is_judged_the_same_way_on_the_rebuilt_release(biblio, proj, monkeypatch, rows, status):
    served = pa.Library.search

    def a_newer_release_is_served(self, query, k=None):
        return {**served(self, query, k), "sha256": "f" * 64, "release": "newer.json", "rows": []}
    monkeypatch.setattr(pa.Library, "search", a_newer_release_is_served)
    r, _v = _judged(proj, biblio, rows)
    assert r.status == {"pass": pa.PASS, "earlier": pa.EARLIER_RULE, "id_not_returned": pa.ID_NOT_RETURNED}[status]


def test_a_rebuilt_release_whose_parse_has_moved_is_unavailable_by_name(biblio):
    data = json.loads(biblio["parsed"].read_text(encoding="utf-8"))
    data["plain_text"] += " moved"
    biblio["parsed"].write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(pa.PriorArtError, match=pa.RELEASE_UNAVAILABLE):
        biblio["lib"].search_release(QUERY, biblio["release"], biblio["sha256"])


# ------------------------------------------------------------------ a release that recorded its rule (SEL-292)

@pytest.fixture
def recorded(proj, tmp_path):
    g = _parsed_graph(tmp_path / "recorded", recorded=True)
    lib = _library(proj, g)
    yield {**g, "lib": lib, "s": lib.s}
    lib.close()


@pytest.fixture
def the_default_moves(recorded, monkeypatch):
    """After the release was built, the installed kit's default becomes the one from before SQ-240."""
    from squiddy import extract
    monkeypatch.setattr(extract, "DEFAULT_BLOCK_KINDS", ("text", "table", "list"))


def test_a_recorded_release_answers_the_same_after_the_default_moves(recorded, the_default_moves):
    assert set(recorded["lib"].search(QUERY)["rows"]) == {BEST, PARAGRAPH_ROW}


def test_a_rebuilt_recorded_release_answers_the_same_after_the_default_moves(recorded, the_default_moves):
    again = recorded["lib"].search_release(QUERY, recorded["release"], recorded["sha256"])
    assert again["index"] == "rebuilt" and set(again["rows"]) == {BEST, PARAGRAPH_ROW}


def test_a_rebuilt_release_with_no_record_takes_the_installed_rule(biblio, monkeypatch):
    from squiddy import extract
    monkeypatch.setattr(extract, "DEFAULT_BLOCK_KINDS", ("text", "table", "list"))
    again = biblio["lib"].search_release(QUERY, biblio["release"], biblio["sha256"])
    assert set(again["rows"]) == {BEST, TEXT_ROW}


def test_no_other_rule_is_tried_on_a_recorded_release(recorded, proj):
    r, _v = _judged(proj, recorded, [BEST, TEXT_ROW])
    assert r.status == pa.ID_NOT_RETURNED and "SQ-240" not in r.detail and "KIT_BLOCK_KINDS" not in r.detail
    assert all("segment_rule" not in x for x in _logged(recorded["s"]))


def test_a_refusal_to_name_the_recorded_rule_is_the_release_being_unavailable(recorded, monkeypatch):
    from squiddy import index as ix

    def refuse(graph, *, commit, version=None):
        raise SystemExit("release_rows refused: two parity records")
    monkeypatch.setattr(ix, pa.KIT_RELEASE_SEGMENT_RULE, refuse)
    with pytest.raises(pa.PriorArtError, match=f"{pa.RELEASE_UNAVAILABLE}.*two parity records"):
        recorded["lib"].search_release(QUERY, recorded["release"], recorded["sha256"])
