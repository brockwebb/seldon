"""Does each release that a repository runs load a seldon.yaml holding `returns.received_touches`, and what does its return writer do with it?"""
import json, sys, tempfile
from pathlib import Path
import yaml
import seldon
from seldon.config import load_project_config
from seldon.core import dispatch as D, returns as RT
doc = yaml.safe_load(open(sys.argv[1]))
doc["returns"] = {"received_touches": ["graphs/critical-thinking-evidence/"]}
root = Path(sys.argv[1]).parent
with tempfile.TemporaryDirectory() as t:
    (Path(t) / "seldon.yaml").write_text(yaml.safe_dump(doc))
    cfg = load_project_config(Path(t))
D.load_dispatch_config(root, cfg)
print(f"code {Path(seldon.__file__).parents[1].name[:12]} | project config loads: {cfg['returns']} | dispatch block loads: yes | "
      f"its return writer reads the key: {hasattr(RT, 'received_touches')}")
