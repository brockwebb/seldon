"""SEL-320 step 6: load every registered repository's dispatch block through this checkout's code, read only.

    PYTHONPATH=. python docs/evidence/shared_secrets_folder/survey.py

Prints whether each block loads and which folders its sessions are refused. Opens each `seldon.yaml` and no folder named.
"""
import os
from pathlib import Path

import yaml

from seldon.core import controls as C
from seldon.core import dispatch as D

FACTORY = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent / "factory"
HOME = str(Path.home())
default = set(C.guard_paths({}))
for name, rel in yaml.safe_load((FACTORY / "seldon.yaml").read_text())["portfolio"]["repositories"].items():
    root = (FACTORY / rel).resolve()
    config = root / "seldon.yaml"
    if not config.is_file():
        print(f"- {name}: no seldon.yaml")
        continue
    if "dispatch" not in (yaml.safe_load(config.read_text()) or {}):
        print(f"- {name}: no dispatch block, so no session is dispatched")
        continue
    try:
        cfg = D.load_dispatch_config(root)
    except D.DispatchConfigError as exc:
        print(f"- {name}: DOES NOT LOAD: {exc}")
        continue
    paths = C.guard_paths(cfg)
    more = [p.replace(HOME, "~") for p in paths if p not in default]
    print(f"- {name}: loads; the default {'refused' if default <= set(paths) else 'MISSING'}; "
          f"its own list {cfg['guard']['deny_paths'] or 'none'}; beyond the default: {more or 'none'}")
