"""SEL-348: the vocabulary folder each reader names, for the real configurations. Reads only.

Usage: PYTHONPATH=<seldon tree> python folders_read.py <project directory>...
Run it with the tree before the change and the tree after it. For each project it prints what `seldon ontology` reads and
what `seldon verify` and `seldon paper glossary` read, each started in the project's own folder.
"""
import contextlib
import inspect
import io
import os
import sys
from pathlib import Path

import yaml

from seldon import config as C
from seldon.commands.ontology import _resolve_vocabulary_paths

os.environ.pop("SELDON_ONTOLOGY_PATH", None)
takes_project = "project_dir" in inspect.signature(C.get_shared_ontology_sources).parameters
print("| project | source | `ontology` reads | `verify` and `paper` read |\n|---|---|---|---|")
for arg in sys.argv[1:]:
    project = Path(arg).resolve()
    config = yaml.safe_load((project / "seldon.yaml").read_text(encoding="utf-8")) or {}
    shared = config.get("shared_ontology")
    if not shared:
        print(f"| {project.name} | (none) | - | - |")
        continue
    os.chdir(project)
    first = shared["vocabularies"][0]
    said = io.StringIO()
    with contextlib.redirect_stderr(said):
        try:
            ingest = str(_resolve_vocabulary_paths()[0]).removesuffix("/" + first)
        except Exception as exc:  # noqa: BLE001 - the refusal is the reading
            ingest = f"refused: {str(exc).splitlines()[0]}"
    if said.getvalue():
        ingest += " (says so)"
    checks = C.get_shared_ontology_sources(config, project) if takes_project else C.get_shared_ontology_sources(config)
    folder = str(checks[0]).removesuffix("/" + first)
    print(f"| {project.name} | `{shared['source']}` | {ingest} | {folder}"
          f"{'' if Path(folder).is_dir() else ' (does not exist)'} |")
