"""SEL-231 evidence: factory DN-026 and DN-027, as committed, verified by whichever seldon is on PYTHONPATH.

Run once with the base commit's code and once with this branch's, and compare the two outputs: the change must leave
every receipt's status and each note's verdict as they were (task step 3, "every receipt in factory DN-026 and DN-027
as committed still verifies"). Read-only for factory: the settings are factory's own, with the query log replaced by
a file under /tmp, and no verdict is recorded and nothing is committed.

    PYTHONPATH=<checkout> python docs/evidence/sel231/factory_verify.py <factory checkout> <out.json>
"""
from __future__ import annotations

import dataclasses
import json
import sys
import tempfile
import time
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

NOTES = ("docs/design/2026-12-08_DN-026_a_product_does_not_own_its_inspection_the_line_inspects_it_against_a_recipe.md",
         "docs/design/2026-12-09_DN-027_what_fct21_decided_the_dispatcher_seams_stop_at_six.md")


def main() -> None:
    factory, out_path = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    config = yaml.safe_load((factory / "seldon.yaml").read_text())
    s = pa.settings(factory, config)
    s = dataclasses.replace(s, log=Path(tempfile.mkdtemp(prefix="sel231_")) / "q.jsonl")
    out = {"seldon": pa.__file__, "notes": {}}
    for rel in NOTES:
        started = time.monotonic()
        v = pa.verify_note(factory / rel, s)
        out["notes"][rel] = {"verdict": v.verdict, "sha256": v.sha256, "problems": v.problems,
                             "receipts": [{"line": r.line, "kind": r.kind, "status": r.status, "detail": r.detail}
                                          for r in v.receipts],
                             "seconds": round(time.monotonic() - started, 1)}
        print(rel, v.verdict, len(v.receipts), "receipts", out["notes"][rel]["seconds"], "s", flush=True)
    out_path.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
