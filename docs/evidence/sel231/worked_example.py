"""SEL-231 evidence: factory DN-026's receipts, cited by reference, verified end to end against factory's own corpora
and graph (AD-036-R62, R63).

DN-026's searches ran before searches saved anything, so this saves DN-026's receipt lines as committed, exactly as
`seldon prior-art search` would have printed and saved them: its 11 internal receipts as one internal search, its one
graph receipt as one graph search. It then writes a scratch note under /tmp that carries, in place of the 12 copied
lines, one `saved receipt:` line under `### Internal` and one `read-none receipt:` line under `### External`, and
verifies that note with factory's settings. Read-only for factory: the query log and the store are under /tmp, no
verdict is recorded and nothing is committed.

    PYTHONPATH=<checkout> python docs/evidence/sel231/worked_example.py <factory checkout> <out.json>
"""
from __future__ import annotations

import dataclasses
import json
import sys
import tempfile
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

DN026 = "docs/design/2026-12-08_DN-026_a_product_does_not_own_its_inspection_the_line_inspects_it_against_a_recipe.md"
READER = "factory coordinator FCT-20"


def main() -> None:
    factory, out_path = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    config = yaml.safe_load((factory / "seldon.yaml").read_text())
    scratch = Path(tempfile.mkdtemp(prefix="sel231_example_"))
    s = dataclasses.replace(pa.settings(factory, config), log=scratch / "q.jsonl")
    parsed = pa.parse_note(factory / DN026)
    internal = [r.raw for r in parsed.subsections["Internal"]]
    graph = [r.raw for r in parsed.subsections["External"]]
    query = parsed.subsections["Internal"][0].query
    si = pa.save_search(s, "internal", query, internal)
    sg = pa.save_search(s, pa.GRAPHS_ARM, query, graph)
    g = parsed.subsections["External"][0]
    read_none = (f"- {pa.READ_NONE_KIND} receipt: saved {sg['id']} | graph {g.graph} | reader {READER} | "
                 f"rows all {len(g.rows)}")
    note = scratch / "DN-026_cited_by_reference.md"
    note.write_text("# DN-026, its prior art cited by reference (SEL-231 worked example)\n\n## Prior art\n\n"
                    "### Internal\n\n" + si["line"] + "\n\n### External\n\n" + read_none + "\n")
    v = pa.verify_note(note, s, include_addenda=False)
    copied = sum(len(x) + 1 for x in internal + graph)
    cited = len(si["line"]) + 1 + len(read_none) + 1
    out = {"dn026": DN026, "saved": {"internal": si, "graph": sg}, "note_lines": [si["line"], read_none],
           "characters": {"copied_receipts": copied, "cited_by_reference": cited},
           "verdict": v.verdict, "problems": v.problems,
           "receipts": [{"kind": r.kind, "status": r.status, "saved": r.saved, "reader": r.reader,
                         "detail": r.detail, "same_as_copied": r.raw in internal + graph} for r in v.receipts]}
    out_path.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("note_lines", "characters", "verdict", "problems")}, indent=1))
    print("statuses:", [r["status"] for r in out["receipts"]])


if __name__ == "__main__":
    main()
