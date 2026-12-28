"""SEL-347 (AD-036 ADDENDUM 37, filing e75d03c7): the receiving repository says what the returns it receives write.

`returns.received_touches` in the CONSUMER's seldon.yaml names paths. A return written there whose section sets no
Touches names them beside its own evidence directory, so the consumer's dispatcher keeps it apart from another writer of
those paths. The incident: critical-thinking-ai's returns wrote its graph while their Touches named only
`docs/evidence/<token>/`, and nothing the answering repository reads could have told it so.
"""
from __future__ import annotations

import pytest
import yaml

from seldon.commands.cc import cc_group
from seldon.core import dispatch as D
from seldon.core import returns as RT
from tests.dispatch_scaffold import git, run_cli
from tests.test_an_answering_session_hears_what_its_consumer_would_refuse import (  # noqa: F401  (fixtures)
    REL, domain_config, other_db, pair,
)

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

GRAPH = "graphs/evidence/"
OWN = "docs/evidence/sq042/"
TITLE = "**Title:** apply what proj landed\n"


def _set(repo, returns) -> None:
    """`returns:` in a repository's seldon.yaml, committed."""
    path = repo / "seldon.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    doc["returns"] = returns
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    git(repo, "commit", "-q", "-am", "what its returns write")


def _dry(pair) -> str:
    out = run_cli(pair.p, cc_group, ["return", REL, "--dry-run"])
    assert out.exit_code == 0, out.output
    return out.output


def _concurrency(text: str) -> tuple:
    h = D.parse_concurrency_headers(text)
    return h["Exclusive"], h["Touches"]


@neo4j_tests
def test_the_consumers_paths_reach_the_return_and_hold_it_apart(pair):
    _set(pair.consumer, {"received_touches": [GRAPH, "corpus/*.yaml"]})
    pair.result(TITLE)
    assert pair.reading()["outcome"] == "pass"
    assert _concurrency(_dry(pair)) == ("no", f"{OWN}, {GRAPH}, corpus/*.yaml")
    done = pair.finish()
    assert done["status"] == "written", done
    text = (pair.consumer / done["rel_path"]).read_text(encoding="utf-8")
    ret = D.parse_concurrency(*_concurrency(text), {})
    assert ret["error"] is None and ret["paths"] == [OWN, GRAPH, "corpus/*.yaml"]
    writer = D.parse_concurrency("no", f"{GRAPH}ledger/x.jsonl", {})
    assert D.touches_overlap(ret, writer, {}), "the planner now keeps it from another writer of the graph"


@neo4j_tests
def test_a_section_or_an_exclusive_return_is_unchanged_and_no_key_changes_nothing(pair):
    """Each text is compared whole with the one written before the key existed."""
    sections = {"plain": TITLE, "touches": TITLE + "**Touches:** pin.txt\n", "exclusive": TITLE + "**Exclusive:** yes\n",
                "nothing": TITLE + "**Nothing to build:** it is live already.\n"}
    before = {}
    for name, headers in sections.items():
        pair.result(headers)
        before[name] = _dry(pair)
    assert _concurrency(before["plain"]) == ("no", OWN)
    assert _concurrency(before["touches"]) == ("no", "pin.txt")
    assert _concurrency(before["exclusive"]) == ("yes", None)

    def now(name):
        pair.result(sections[name])
        return _unstamped(_dry(pair))

    _set(pair.consumer, {"received_touches": [GRAPH]})
    for name in ("touches", "exclusive", "nothing"):
        assert now(name) == _unstamped(before[name]), name
    assert now("plain") != _unstamped(before["plain"])
    # `returns.headers` there is for the returns the consumer itself writes elsewhere; it says nothing of this one.
    _set(pair.consumer, {"headers": {"Exclusive": "yes"}})
    assert _unstamped(_dry(pair)) == _unstamped(before["plain"])


def _unstamped(text: str) -> str:
    """The return without its commit line: each RESULT here is a commit of its own."""
    return "\n".join(line for line in text.splitlines() if not line.startswith("- The commit: "))


MALFORMED = [
    ("graphs/", "'graphs/'"),
    ({"paths": ["graphs/"]}, "graphs/"),
    ([""], "''"),
    ([7], "7"),
    (["the graph, when it changes"], "the graph, when it changes"),
    (["/Users/x/graphs/"], "/Users/x/graphs/"),
    (["../graphs/"], "../graphs/"),
    (["none"], "none"),
    (["graphs/,corpus/"], "graphs/,corpus/"),
    (["a_lock_nobody_declared"], "a_lock_nobody_declared"),
]


@pytest.mark.parametrize("value, shown", MALFORMED, ids=[repr(v) for v, _ in MALFORMED])
def test_a_value_that_is_not_a_list_of_paths_is_refused_naming_the_key_and_the_entry(value, shown):
    with pytest.raises(ValueError) as said:
        RT.received_touches({"returns": {"received_touches": value}})
    assert "`returns.received_touches`" in str(said.value) and shown in str(said.value)


def test_nothing_said_is_no_path():
    for config in (None, {}, {"returns": None}, {"returns": {}}, {"returns": {"received_touches": None}},
                   {"returns": {"received_touches": []}}):
        assert RT.received_touches(config) == []
    with pytest.raises(ValueError, match="`returns` must be a mapping"):
        RT.received_touches({"returns": ["received_touches"]})


@neo4j_tests
def test_a_malformed_value_is_refused_in_words_by_the_gate_and_the_dry_run(pair):
    """The words name the file, the key and the value, and the line that lets the session end without the consumer."""
    _set(pair.consumer, {"received_touches": ["the graph, when it changes"]})
    pair.result(TITLE)
    before = pair.consumer_now()
    gate = pair.reading()
    dry = run_cli(pair.p, cc_group, ["return", REL, "--dry-run"])
    assert gate["outcome"] == "fail" and dry.exit_code == 1, (gate, dry.output)
    for said in (gate["message"], dry.output):
        for words in ("consumer's seldon.yaml", "`returns.received_touches`", "'the graph, when it changes'",
                      "Set `**Touches:**` in the section"):
            assert words in said, (words, said)
    assert pair.consumer_now() == before
    pair.result(TITLE + "**Touches:** docs/evidence/x/\n")
    assert pair.reading()["outcome"] == "pass", "a section that says it itself does not read the key"


def test_the_paths_are_added_to_what_the_answering_repository_sets_for_all_its_returns():
    """`returns.headers` in the producer is not the section: it knows nothing of this consumer."""
    def touches(headers, paths=(GRAPH,)):
        return RT._with_default_touches(headers, "FAC-7", list(paths)).get("Touches")
    assert touches({"Exclusive": "no", "Touches": "docs/a/"}) == f"docs/a/, {GRAPH}"
    assert touches({"Exclusive": "no", "Touches": "docs/a/."}) == f"docs/a/, {GRAPH}"
    assert touches({"Exclusive": "no", "Touches": "none"}) == GRAPH
    assert touches({"Exclusive": "yes"}) is None
    assert touches({"Exclusive": "no"}, ()) == "docs/evidence/fac7/"


def test_a_resource_the_consumer_declares_may_be_named():
    """An entry is one Touches item, read by the grammar the return's own line is read by."""
    config = {"dispatch": {"resources": {"graph": [GRAPH]}}, "returns": {"received_touches": ["graph"]}}
    assert RT.received_touches(config) == ["graph"]
    with pytest.raises(ValueError, match="graph"):
        RT.received_touches({"returns": {"received_touches": ["graph"]}})
